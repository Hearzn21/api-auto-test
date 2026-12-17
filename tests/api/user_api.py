"""用户接口封装。

设计目的:接口地址、参数结构只在这里维护一份。
若被测服务接口字段变更,只需改这里,所有用例不受影响。
"""
from tests.common.request_client import ApiClient


class UserApi:
    def __init__(self, client: ApiClient):
        self.client = client

    def register(self, username: str, password: str):
        return self.client.post("/api/register", json={"username": username, "password": password})

    def login(self, username: str, password: str):
        return self.client.post("/api/login", json={"username": username, "password": password})
