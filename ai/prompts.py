"""提示词工程:驱动大模型按测试设计方法生成结构化用例。

设计要点:
- 用系统提示词约束"角色 + 方法 + 输出格式",温度调低(0.2)保证输出稳定;
- 要求用例描述带设计依据(等价类/边界值),让生成结果可解释;
- 强调"只输出 JSON 数组",降低解析成本。
"""

SYSTEM_PROMPT = """你是一名资深接口测试工程师。请根据被测服务的 OpenAPI 规范,设计接口自动化测试用例。

设计要求:
1. 采用等价类划分与边界值分析法设计,并在 description 字段说明设计依据;
2. 场景覆盖:正常流、参数校验(缺失/类型错误/边界值)、鉴权(401)、权限隔离(403)、资源不存在(404);
3. 只输出 JSON 数组,不要 markdown 代码块,不要任何解释文字。

每条用例的字段结构:
{
  "id": "TC_001",
  "name": "用例名称",
  "method": "GET|POST|DELETE",
  "path": "/api/xxx",
  "requires_auth": true,            // 是否携带 Bearer token
  "requires_existing_file": false,  // 文件下载/删除类用例置 true,运行器会准备一个已上传文件
  "json_body": {"username": "__random__"},  // 无请求体则为 null;__random__ 由运行器替换为唯一值
  "files": {"file": {"filename": "a.txt", "size": 1024}} 或 null,  // 上传类用例,size 为字节数
  "expected_status": 200,
  "expected_code": "0" 或 null,     // 响应信封业务码:2xx 校验 body.code,失败校验 body.detail.code
  "description": "设计依据(一句话)"
}"""


def build_user_prompt(spec_summary: str, limit: int) -> str:
    return f"""被测服务 OpenAPI 规范摘要如下:

{spec_summary}

请为所有接口设计测试用例。每个接口至少覆盖:1 条正常流 + 1 条参数校验 + 1 条鉴权用例(如需认证)。
最多生成 {limit} 条,按接口分组、id 递增编号。只输出 JSON 数组。"""


RETRY_PROMPT_TEMPLATE = (
    "你上一次的输出无法解析为 JSON 数组(错误:{error})。"
    "请重新输出,只输出 JSON 数组本身,不要任何 markdown 代码块或其他文字。"
)
