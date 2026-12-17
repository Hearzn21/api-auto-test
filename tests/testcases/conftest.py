"""全局 fixture:测试客户端、数据库助手、会话级登录态、临时文件。

fixture scope 设计说明:
- session 级:整个测试会话只执行一次(注册用户、创建客户端);
- function 级:每个用例执行一次(uploaded_file 用后自动清理,保证用例独立)。
"""
import uuid

import pytest

from tests.api.file_api import FileApi
from tests.api.user_api import UserApi
from tests.common.db_helper import DbHelper
from tests.common.request_client import ApiClient


@pytest.fixture(scope="session")
def client() -> ApiClient:
    """统一请求客户端,复用连接池提升执行效率。"""
    return ApiClient()


@pytest.fixture(scope="session")
def db() -> DbHelper:
    """数据库断言助手(直连被测服务同款数据库)。"""
    return DbHelper()


@pytest.fixture(scope="session")
def user_api(client) -> UserApi:
    return UserApi(client)


@pytest.fixture(scope="session")
def registered_user(client) -> dict:
    """会话级测试用户:注册一次、登录一次,token 全程复用。

    使用 uuid 保证每次运行用户名唯一,测试可重复执行;
    需要独立用户的用例请自行注册带 uuid 的新用户。
    """
    username = f"tester_{uuid.uuid4().hex[:8]}"
    password = "Test@123456"
    resp = client.post("/api/register", json={"username": username, "password": password})
    assert resp.status_code == 201, f"测试用户注册失败: {resp.text}"
    login_resp = client.post("/api/login", json={"username": username, "password": password})
    assert login_resp.status_code == 200, f"测试用户登录失败: {login_resp.text}"
    return {"username": username, "password": password, "token": login_resp.json()["data"]["token"]}


@pytest.fixture(scope="session")
def auth_headers(registered_user) -> dict:
    return {"Authorization": f"Bearer {registered_user['token']}"}


@pytest.fixture(scope="session")
def file_api(client, registered_user) -> FileApi:
    return FileApi(client, token=registered_user["token"])


@pytest.fixture()
def uploaded_file(file_api):
    """上传一个临时文件,用例结束后自动删除,保证用例间数据独立。"""
    filename = f"tmp_{uuid.uuid4().hex[:8]}.txt"
    content = b"hello api test"
    resp = file_api.upload(filename, content)
    assert resp.status_code == 201, f"准备测试数据(上传)失败: {resp.text}"
    file_id = resp.json()["data"]["file_id"]
    yield {"file_id": file_id, "filename": filename, "content": content}
    file_api.delete(file_id)  # 清理:即使用例失败也会执行
