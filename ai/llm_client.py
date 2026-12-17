"""LLM 客户端:真实大模型(OpenAI 兼容协议)与离线规则生成器(降级方案)。"""
import json

import requests

from ai.config import (
    AI_API_KEY,
    AI_BASE_URL,
    AI_MAX_TOKENS,
    AI_MODEL,
    AI_TEMPERATURE,
    AI_TIMEOUT,
)


class LlmClient:
    """真实大模型客户端:POST /chat/completions(OpenAI 兼容协议)。

    默认对接 DeepSeek;通过 AI_BASE_URL/AI_MODEL 环境变量可切换
    OpenAI、通义千问等任何兼容该协议的模型服务。
    """

    def chat(self, system: str, user: str) -> str:
        if not AI_API_KEY:
            raise RuntimeError("未配置 API Key:请设置环境变量 DEEPSEEK_API_KEY,或使用 --mock 离线模式")
        resp = requests.post(
            f"{AI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {AI_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": AI_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": AI_TEMPERATURE,
                "max_tokens": AI_MAX_TOKENS,
            },
            timeout=AI_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def _build_rule_cases(spec: dict) -> list:
    """按测试设计方法(等价类/边界值)从 OpenAPI 规范确定性生成用例。

    既是 Mock 演示,也是 AI 生成的降级方案:大模型不可用时工具依然可用。
    __random__ / __existing_user__ / __existing_file_id__ 等占位符由运行器替换。
    """
    cases = []

    def add(case):
        case.setdefault("requires_auth", False)
        case.setdefault("requires_existing_file", False)
        case.setdefault("json_body", None)
        case.setdefault("files", None)
        cases.append(case)

    # ---- 用户模块 ----
    add({"id": "TC_001", "name": "注册-成功", "method": "POST", "path": "/api/register",
         "json_body": {"username": "__random__", "password": "Abc@123456"},
         "expected_status": 201, "expected_code": "0",
         "description": "正常流:合法用户名与密码,等价类有效值"})
    add({"id": "TC_002", "name": "注册-重复用户名", "method": "POST", "path": "/api/register",
         "requires_existing_user": True,
         "json_body": {"username": "__existing_user__", "password": "__existing_password__"},
         "expected_status": 409, "expected_code": "USER_EXISTS",
         "description": "异常流:用户名唯一性约束"})
    add({"id": "TC_003", "name": "注册-用户名过短", "method": "POST", "path": "/api/register",
         "json_body": {"username": "ab", "password": "Abc@123456"},
         "expected_status": 422,
         "description": "边界值:用户名最小长度 3,取 2 字符"})
    add({"id": "TC_004", "name": "注册-用户名类型错误", "method": "POST", "path": "/api/register",
         "json_body": {"username": 12345, "password": "Abc@123456"},
         "expected_status": 422,
         "description": "参数校验:字段类型错误"})
    add({"id": "TC_005", "name": "注册-缺少密码字段", "method": "POST", "path": "/api/register",
         "json_body": {"username": "__random__"},
         "expected_status": 422,
         "description": "参数校验:必填字段缺失"})

    add({"id": "TC_006", "name": "登录-成功", "method": "POST", "path": "/api/login",
         "requires_existing_user": True,
         "json_body": {"username": "__existing_user__", "password": "__existing_password__"},
         "expected_status": 200, "expected_code": "0",
         "description": "正常流:正确凭据登录并返回 token"})
    add({"id": "TC_007", "name": "登录-密码错误", "method": "POST", "path": "/api/login",
         "requires_existing_user": True,
         "json_body": {"username": "__existing_user__", "password": "Wrong@123"},
         "expected_status": 401, "expected_code": "BAD_CREDENTIALS",
         "description": "异常流:错误密码统一返回 401"})
    add({"id": "TC_008", "name": "登录-空用户名空密码", "method": "POST", "path": "/api/login",
         "json_body": {"username": "", "password": ""},
         "expected_status": 401, "expected_code": "BAD_CREDENTIALS",
         "description": "边界值:空输入不泄露用户是否存在"})

    # ---- 文件上传 ----
    add({"id": "TC_009", "name": "上传-成功", "method": "POST", "path": "/api/files/upload",
         "requires_auth": True,
         "files": {"file": {"filename": "ai_test.txt", "size": 1024}},
         "expected_status": 201, "expected_code": "0",
         "description": "正常流:1KB 文本文件上传"})
    add({"id": "TC_010", "name": "上传-缺少 token", "method": "POST", "path": "/api/files/upload",
         "files": {"file": {"filename": "a.txt", "size": 8}},
         "expected_status": 401, "expected_code": "NO_TOKEN",
         "description": "鉴权:未携带认证令牌"})
    add({"id": "TC_011", "name": "上传-空文件内容", "method": "POST", "path": "/api/files/upload",
         "requires_auth": True,
         "files": {"file": {"filename": "empty.txt", "size": 0}},
         "expected_status": 400, "expected_code": "EMPTY_FILE",
         "description": "边界值:0 字节文件"})
    add({"id": "TC_012", "name": "上传-空文件名", "method": "POST", "path": "/api/files/upload",
         "requires_auth": True,
         "files": {"file": {"filename": "", "size": 8}},
         "expected_status": 400, "expected_code": "EMPTY_FILENAME",
         "description": "边界值:文件名为空"})
    add({"id": "TC_013", "name": "上传-超过大小上限", "method": "POST", "path": "/api/files/upload",
         "requires_auth": True,
         "files": {"file": {"filename": "big.bin", "size": 10485761}},
         "expected_status": 413, "expected_code": "FILE_TOO_LARGE",
         "description": "边界值:10MB 上限 + 1 字节"})

    # ---- 文件列表 ----
    add({"id": "TC_014", "name": "列表-成功", "method": "GET", "path": "/api/files/list",
         "requires_auth": True, "expected_status": 200, "expected_code": "0",
         "description": "正常流:返回当前用户文件列表"})
    add({"id": "TC_015", "name": "列表-缺少 token", "method": "GET", "path": "/api/files/list",
         "expected_status": 401, "expected_code": "NO_TOKEN",
         "description": "鉴权:未携带认证令牌"})

    # ---- 文件下载 ----
    add({"id": "TC_016", "name": "下载-成功", "method": "GET", "path": "/api/files/download/__existing_file_id__",
         "requires_auth": True, "requires_existing_file": True,
         "expected_status": 200,
         "description": "正常流:下载自己上传的文件"})
    add({"id": "TC_017", "name": "下载-文件不存在", "method": "GET", "path": "/api/files/download/99999999",
         "requires_auth": True,
         "expected_status": 404, "expected_code": "FILE_NOT_FOUND",
         "description": "异常流:资源不存在"})
    add({"id": "TC_018", "name": "下载-缺少 token", "method": "GET", "path": "/api/files/download/1",
         "expected_status": 401, "expected_code": "NO_TOKEN",
         "description": "鉴权:未携带认证令牌"})

    # ---- 文件删除 ----
    add({"id": "TC_019", "name": "删除-成功", "method": "DELETE", "path": "/api/files/__existing_file_id__",
         "requires_auth": True, "requires_existing_file": True,
         "expected_status": 200, "expected_code": "0",
         "description": "正常流:删除自己的文件"})
    add({"id": "TC_020", "name": "删除-文件不存在", "method": "DELETE", "path": "/api/files/99999999",
         "requires_auth": True,
         "expected_status": 404, "expected_code": "FILE_NOT_FOUND",
         "description": "异常流:删除不存在的资源"})
    add({"id": "TC_021", "name": "删除-缺少 token", "method": "DELETE", "path": "/api/files/1",
         "expected_status": 401, "expected_code": "NO_TOKEN",
         "description": "鉴权:未携带认证令牌"})

    # ---- 健康检查与调试接口 ----
    add({"id": "TC_022", "name": "健康检查", "method": "GET", "path": "/health",
         "expected_status": 200,
         "description": "正常流:服务存活探测"})
    add({"id": "TC_023", "name": "慢接口-正常返回", "method": "GET", "path": "/api/debug/slow?seconds=0",
         "expected_status": 200, "expected_code": "0",
         "description": "正常流:调试慢接口 0 秒睡眠"})
    add({"id": "TC_024", "name": "调试接口-服务端 500", "method": "GET", "path": "/api/debug/error",
         "expected_status": 500,
         "description": "异常流:模拟服务端内部错误"})
    add({"id": "TC_025", "name": "路由不存在", "method": "GET", "path": "/api/no_such_route",
         "expected_status": 404,
         "description": "异常流:访问未定义路由"})
    add({"id": "TC_026", "name": "方法不允许", "method": "GET", "path": "/api/register",
         "expected_status": 405,
         "description": "异常流:对 POST 接口使用 GET"})

    return cases


class MockLlmClient:
    """离线规则生成器:不调用大模型,直接按测试设计方法从规范生成确定性用例。"""

    def build_cases(self, spec: dict) -> list:
        return _build_rule_cases(spec)
