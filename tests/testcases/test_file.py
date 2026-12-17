"""文件模块测试:上传、下载、删除、列表、鉴权与权限隔离。"""
import uuid

import allure
import pytest


@allure.feature("文件模块")
class TestUpload:

    @allure.story("上传-成功")
    @pytest.mark.smoke
    def test_upload_success(self, file_api):
        filename = f"报告_{uuid.uuid4().hex[:6]}.txt"
        content = "hello world".encode("utf-8")
        resp = file_api.upload(filename, content)
        assert resp.status_code == 201, f"预期 201,实际 {resp.status_code}: {resp.text}"
        body = resp.json()
        assert body["data"]["filename"] == filename, "返回的文件名应与上传一致"
        assert body["data"]["size"] == len(content), "返回的文件大小应与实际一致"
        file_api.delete(body["data"]["file_id"])  # 清理测试数据

    @allure.story("上传-鉴权校验")
    @pytest.mark.parametrize("headers", [
        pytest.param(None, id="缺少token"),
        pytest.param({"Authorization": "Bearer invalid.token.here"}, id="无效token"),
    ])
    def test_upload_requires_auth(self, client, headers):
        resp = client.post("/api/files/upload", headers=headers,
                           files={"file": ("a.txt", b"x")})
        assert resp.status_code == 401, f"预期 401,实际 {resp.status_code}: {resp.text}"


@allure.feature("文件模块")
class TestDownload:

    @allure.story("下载-成功且内容一致")
    def test_download_content_matches(self, file_api, uploaded_file):
        resp = file_api.download(uploaded_file["file_id"])
        assert resp.status_code == 200
        assert resp.content == uploaded_file["content"], "下载内容必须与上传内容逐字节一致"

    @allure.story("下载-文件不存在")
    def test_download_not_found(self, file_api):
        resp = file_api.download(99999999)
        assert resp.status_code == 404
        assert resp.json()["detail"]["code"] == "FILE_NOT_FOUND"

    @allure.story("下载-鉴权校验")
    @pytest.mark.parametrize("headers", [
        pytest.param(None, id="缺少token"),
        pytest.param({"Authorization": "Bearer invalid.token.here"}, id="无效token"),
    ])
    def test_download_requires_auth(self, client, headers, uploaded_file):
        resp = client.get(f"/api/files/download/{uploaded_file['file_id']}", headers=headers)
        assert resp.status_code == 401, f"预期 401,实际 {resp.status_code}"


@allure.feature("文件模块")
class TestDelete:

    @allure.story("删除-成功后再删返回 404")
    def test_delete_success_then_not_found(self, file_api):
        resp = file_api.upload(f"del_{uuid.uuid4().hex[:6]}.txt", b"to be deleted")
        assert resp.status_code == 201
        file_id = resp.json()["data"]["file_id"]
        assert file_api.delete(file_id).status_code == 200
        again = file_api.delete(file_id)
        assert again.status_code == 404, "重复删除应返回 404"

    @allure.story("删除-鉴权校验")
    @pytest.mark.parametrize("headers", [
        pytest.param(None, id="缺少token"),
        pytest.param({"Authorization": "Bearer invalid.token.here"}, id="无效token"),
    ])
    def test_delete_requires_auth(self, client, headers, uploaded_file):
        resp = client.delete(f"/api/files/{uploaded_file['file_id']}", headers=headers)
        assert resp.status_code == 401, f"预期 401,实际 {resp.status_code}"


@allure.feature("文件模块")
class TestListAndPermission:

    @allure.story("列表-返回当前用户文件")
    def test_list_files(self, file_api, uploaded_file):
        resp = file_api.list()
        assert resp.status_code == 200
        file_ids = [item["file_id"] for item in resp.json()["data"]]
        assert uploaded_file["file_id"] in file_ids, "列表应包含刚上传的文件"

    @allure.story("权限-用户间文件隔离")
    def test_user_cannot_access_others_file(self, client, uploaded_file):
        """A 用户上传的文件,B 用户既不能下载也不能删除(403)。"""
        user_b = f"user_b_{uuid.uuid4().hex[:8]}"
        assert client.post("/api/register", json={
            "username": user_b, "password": "Bbb@123456",
        }).status_code == 201
        login_b = client.post("/api/login", json={"username": user_b, "password": "Bbb@123456"})
        headers_b = {"Authorization": f"Bearer {login_b.json()['data']['token']}"}
        fid = uploaded_file["file_id"]
        assert client.get(f"/api/files/download/{fid}", headers=headers_b).status_code == 403
        assert client.delete(f"/api/files/{fid}", headers=headers_b).status_code == 403
