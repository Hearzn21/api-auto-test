"""文件接口封装:统一处理 Authorization 请求头。"""
from tests.common.request_client import ApiClient


class FileApi:
    def __init__(self, client: ApiClient, token: str | None = None):
        self.client = client
        self.token = token

    def _headers(self, extra: dict | None = None) -> dict:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if extra:
            headers.update(extra)
        return headers

    def upload(self, filename: str, content: bytes, content_type: str = "application/octet-stream"):
        return self.client.post(
            "/api/files/upload",
            headers=self._headers(),
            files={"file": (filename, content, content_type)},
        )

    def list(self):
        return self.client.get("/api/files/list", headers=self._headers())

    def download(self, file_id: int):
        return self.client.get(f"/api/files/download/{file_id}", headers=self._headers())

    def delete(self, file_id: int):
        return self.client.delete(f"/api/files/{file_id}", headers=self._headers())
