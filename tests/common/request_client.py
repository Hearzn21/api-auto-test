"""HTTP 请求统一封装。

所有用例通过 ApiClient 发请求,而不是直接使用 requests:
- 统一 base_url:环境切换只改配置,用例零改动;
- 统一超时:默认 10 秒,特殊场景(如超时测试)可单独指定;
- 统一日志:每次请求的报文都会写入 logs/test.log,失败可回溯。
"""
import requests

from tests.common.logger import get_logger
from tests.config.settings import CONFIG

logger = get_logger("request")


class ApiClient:
    def __init__(self, base_url: str | None = None, timeout: float | None = None, token: str | None = None):
        self.base_url = base_url or CONFIG["base_url"]
        self.timeout = timeout or CONFIG["timeout"]
        self.session = requests.Session()
        if token:
            self.session.headers.update({"Authorization": f"Bearer {token}"})

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = self.base_url + path
        kwargs.setdefault("timeout", self.timeout)
        # 注意:生产环境日志需对密码、token 等敏感字段脱敏
        logger.info(">>> [%s] %s params=%s json=%s", method.upper(), url, kwargs.get("params"), kwargs.get("json"))
        resp = self.session.request(method, url, **kwargs)
        logger.info("<<< [%s] %s -> status=%s body=%s", method.upper(), url, resp.status_code, resp.text[:500])
        return resp

    def get(self, path: str, **kwargs) -> requests.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> requests.Response:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs) -> requests.Response:
        return self.request("DELETE", path, **kwargs)
