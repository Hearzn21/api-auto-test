"""用例执行器:自动执行生成的用例,统计"用例有效率"(通过率)。

支持用例中的动态占位符,生成与执行解耦:
- __random__:随机唯一值(用户名等);
- __existing_user__ / __existing_password__:运行器准备的测试账号;
- 路径中的 __existing_file_id__:运行器按用例需要现场上传的临时文件。
"""
import uuid

import requests

from ai.config import DEFAULT_SERVICE_URL


class CaseRunner:
    def __init__(self, cases: list, service_url: str | None = None):
        self.cases = cases
        self.base_url = (service_url or DEFAULT_SERVICE_URL).rstrip("/")
        self.token: str | None = None
        self.username: str | None = None
        self.password: str | None = None

    def _prepare(self):
        """准备共享登录态(任一用例需要认证/已存在账号/已存在文件时注册并登录一次)。"""
        need_auth = any(
            c.get("requires_auth") or c.get("requires_existing_file") or c.get("requires_existing_user")
            for c in self.cases
        )
        if not need_auth:
            return
        self.username = f"ai_runner_{uuid.uuid4().hex[:8]}"
        self.password = "AiRun@123456"
        resp = requests.post(
            f"{self.base_url}/api/register",
            json={"username": self.username, "password": self.password},
            timeout=30,
        )
        if resp.status_code != 201:
            raise RuntimeError(f"准备测试账号失败: {resp.status_code} {resp.text}")
        login = requests.post(
            f"{self.base_url}/api/login",
            json={"username": self.username, "password": self.password},
            timeout=30,
        )
        if login.status_code != 200:
            raise RuntimeError(f"登录失败: {login.status_code} {login.text}")
        self.token = login.json()["data"]["token"]

    def _upload_fixture_file(self, headers: dict) -> str:
        resp = requests.post(
            f"{self.base_url}/api/files/upload",
            headers=headers,
            files={"file": (f"fx_{uuid.uuid4().hex[:6]}.txt", b"ai fixture")},
            timeout=30,
        )
        if resp.status_code != 201:
            raise RuntimeError(f"准备测试文件失败: {resp.status_code} {resp.text}")
        return str(resp.json()["data"]["file_id"])

    def _resolve_dynamic(self, value):
        """递归替换占位符。"""
        if isinstance(value, str):
            if value == "__random__":
                return f"u_{uuid.uuid4().hex[:8]}"
            if value == "__existing_user__":
                return self.username
            if value == "__existing_password__":
                return self.password
            return value
        if isinstance(value, dict):
            return {k: self._resolve_dynamic(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self._resolve_dynamic(v) for v in value]
        return value

    def _run_one(self, case: dict) -> dict:
        method = str(case.get("method", "GET")).upper()
        path = str(case.get("path", ""))
        headers = {}
        if case.get("requires_auth"):
            headers["Authorization"] = f"Bearer {self.token}"

        # 需要已存在文件的用例:现场上传一个临时文件,保证用例间相互独立
        if case.get("requires_existing_file"):
            file_id = self._upload_fixture_file(headers)
            path = path.replace("__existing_file_id__", file_id)

        kwargs = {"timeout": 30}
        json_body = case.get("json_body")
        if json_body:
            kwargs["json"] = self._resolve_dynamic(json_body)
        files_spec = case.get("files")
        if files_spec:
            files = {}
            for field, meta in files_spec.items():
                content = b"x" * int(meta.get("size", 0))
                files[field] = (meta.get("filename", "f.bin"), content)
            kwargs["files"] = files

        resp = requests.request(method, self.base_url + path, headers=headers, **kwargs)

        ok = resp.status_code == case.get("expected_status")
        detail = ""
        expected_code = case.get("expected_code")
        if ok and expected_code:
            try:
                data = resp.json()
                if 200 <= resp.status_code < 300:
                    ok = str(data.get("code")) == str(expected_code)
                    detail = f'code={data.get("code")}'
                else:
                    actual = data.get("detail", {}).get("code")
                    ok = actual == expected_code
                    detail = f'detail.code={actual}'
            except ValueError:
                ok = False
                detail = "响应非 JSON,无法校验业务码"
        if not ok and not detail:
            detail = resp.text[:150]
        return {
            "id": case.get("id"),
            "name": case.get("name"),
            "result": "PASS" if ok else "FAIL",
            "expected": case.get("expected_status"),
            "actual": resp.status_code,
            "detail": detail,
        }

    def run(self) -> dict:
        self._prepare()
        results = [self._run_one(c) for c in self.cases]
        passed = sum(1 for r in results if r["result"] == "PASS")
        total = len(results)
        return {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": f"{passed / total * 100:.1f}%" if total else "0%",
            "results": results,
        }
