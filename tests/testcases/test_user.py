"""用户模块测试:注册、登录、错误密码、参数校验、token 联动。

设计说明:
- 正常流用例使用唯一用户名(uuid),保证可重复执行;
- 参数校验用例用 @pytest.mark.parametrize 数据驱动,
  新增校验场景只需加一行参数。
"""
import uuid

import allure
import pytest


@allure.feature("用户模块")
class TestRegister:

    @allure.story("注册-成功")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    def test_register_success(self, client):
        username = f"user_{uuid.uuid4().hex[:8]}"
        password = "Abc@123456"
        with allure.step("发送注册请求"):
            resp = client.post("/api/register", json={"username": username, "password": password})
        allure.attach(resp.text, "响应报文", allure.attachment_type.JSON)
        assert resp.status_code == 201, f"预期 201,实际 {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["code"] == 0, "业务码应为 0"
        assert body["data"]["username"] == username
        assert isinstance(body["data"]["user_id"], int) and body["data"]["user_id"] > 0

    @allure.story("注册-用户名已存在")
    def test_register_duplicate_username(self, client, registered_user):
        resp = client.post("/api/register", json={
            "username": registered_user["username"],
            "password": "Another@123",
        })
        assert resp.status_code == 409, f"预期 409,实际 {resp.status_code}: {resp.text}"
        assert resp.json()["detail"]["code"] == "USER_EXISTS"

    @allure.story("注册-非法参数")
    @pytest.mark.parametrize("payload", [
        pytest.param({"username": "", "password": "Abc@123456"}, id="空用户名"),
        pytest.param({"username": "ab", "password": "Abc@123456"}, id="用户名过短-2字符"),
        pytest.param({"username": "a" * 65, "password": "Abc@123456"}, id="用户名超长-65字符"),
        pytest.param({"username": "ok_user_01", "password": ""}, id="空密码"),
        pytest.param({"username": "ok_user_02", "password": "12345"}, id="密码过短-5字符"),
        pytest.param({"username": "ok_user_03", "password": "p" * 65}, id="密码超长-65字符"),
        pytest.param({"username": 12345, "password": "Abc@123456"}, id="用户名类型错误"),
        pytest.param({"username": "ok_user_04"}, id="缺少密码字段"),
    ])
    def test_register_invalid_params(self, client, payload):
        resp = client.post("/api/register", json=payload)
        assert resp.status_code == 422, f"预期 422,实际 {resp.status_code}: {resp.text}"


@allure.feature("用户模块")
class TestLogin:

    @allure.story("登录-成功")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.smoke
    def test_login_success(self, client, registered_user):
        resp = client.post("/api/login", json={
            "username": registered_user["username"],
            "password": registered_user["password"],
        })
        assert resp.status_code == 200, f"预期 200,实际 {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["code"] == 0
        assert body["data"]["token"], "登录成功必须返回 token"
        assert body["data"]["user_id"] > 0

    @allure.story("登录-密码错误")
    def test_login_wrong_password(self, client, registered_user):
        resp = client.post("/api/login", json={
            "username": registered_user["username"],
            "password": "Wrong@123456",
        })
        assert resp.status_code == 401, f"预期 401,实际 {resp.status_code}: {resp.text}"
        assert resp.json()["detail"]["code"] == "BAD_CREDENTIALS"

    @allure.story("登录-用户不存在")
    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/login", json={
            "username": f"ghost_{uuid.uuid4().hex[:8]}",
            "password": "Abc@123456",
        })
        assert resp.status_code == 401
        assert resp.json()["detail"]["code"] == "BAD_CREDENTIALS"

    @allure.story("登录-token 可访问受保护接口")
    def test_token_grants_access_to_protected_api(self, client, registered_user):
        """注册 → 登录 → 携带 token 访问受保护接口,验证认证链路闭环。"""
        headers = {"Authorization": f"Bearer {registered_user['token']}"}
        resp = client.get("/api/files/list", headers=headers)
        assert resp.status_code == 200, f"携带有效 token 应能访问,实际 {resp.status_code}"
        assert resp.json()["code"] == 0
