"""异常测试:服务端异常、非法请求与客户端超时处理。"""
import allure
import pytest
import requests

from tests.common.request_client import ApiClient


@allure.feature("异常测试")
class TestException:

    @allure.story("慢接口-客户端超时")
    def test_slow_api_triggers_client_timeout(self):
        """客户端超时保护:设置 1 秒超时访问 5 秒慢接口,应抛出 Timeout 而不是无限等待。"""
        fast_client = ApiClient(timeout=1)
        with pytest.raises(requests.exceptions.Timeout):
            fast_client.get("/api/debug/slow?seconds=5")

    @allure.story("服务端-内部错误返回 500")
    def test_server_internal_error(self, client):
        resp = client.get("/api/debug/error")
        assert resp.status_code == 500, f"模拟 500 场景,实际 {resp.status_code}"

    @allure.story("路由-不存在返回 404")
    def test_not_found_route(self, client):
        resp = client.get("/api/no_such_route")
        assert resp.status_code == 404

    @allure.story("方法-不允许返回 405")
    def test_method_not_allowed(self, client):
        resp = client.get("/api/register")  # 该接口只允许 POST
        assert resp.status_code == 405

    @allure.story("请求体-上传缺少文件字段返回 422")
    def test_upload_missing_file_field(self, client, auth_headers):
        resp = client.post("/api/files/upload", headers=auth_headers)  # 不带 file 字段
        assert resp.status_code == 422
