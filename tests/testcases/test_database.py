"""数据库测试:校验接口操作前后数据库数据的一致性。

通过 DbHelper 直连与被测服务相同的数据库:
- 断言接口声称的数据变化真实落库;
- 断言安全要求(如密码不明文存储);
- 断言接口操作与磁盘文件的一致性。
"""
import os
import uuid

import allure


@allure.feature("数据库测试")
class TestDatabaseConsistency:

    @allure.story("注册-数据落库且密码加密")
    def test_register_persists_hashed_user(self, client, db):
        username = f"dbu_{uuid.uuid4().hex[:8]}"
        password = "Plain@123"
        resp = client.post("/api/register", json={"username": username, "password": password})
        assert resp.status_code == 201
        row = db.query_one(
            "SELECT id, username, password_hash FROM users WHERE username = :u", u=username
        )
        assert row is not None, "注册成功后 users 表必须存在该用户"
        assert row[1] == username
        assert row[2] != password, "数据库不得存储明文密码"
        assert row[2].startswith("pbkdf2$"), "密码应使用 pbkdf2 哈希格式存储"

    @allure.story("上传-元数据与磁盘文件一致")
    def test_upload_meta_matches_disk(self, file_api, db):
        filename = f"db_{uuid.uuid4().hex[:8]}.bin"
        content = b"database consistency check"
        resp = file_api.upload(filename, content)
        file_id = resp.json()["data"]["file_id"]
        row = db.query_one(
            "SELECT filename, size, storage_path FROM files WHERE id = :fid", fid=file_id
        )
        assert row[0] == filename, "files.filename 应与上传文件名一致"
        assert row[1] == len(content), "files.size 应等于实际上传字节数"
        assert os.path.exists(row[2]), "磁盘上必须存在对应存储文件"
        file_api.delete(file_id)

    @allure.story("删除-数据库与磁盘同时清理")
    def test_delete_cleans_db_and_disk(self, file_api, db):
        resp = file_api.upload(f"bye_{uuid.uuid4().hex[:8]}.txt", b"goodbye")
        file_id = resp.json()["data"]["file_id"]
        row = db.query_one("SELECT storage_path FROM files WHERE id = :fid", fid=file_id)
        assert file_api.delete(file_id).status_code == 200
        assert db.query_one("SELECT id FROM files WHERE id = :fid", fid=file_id) is None, \
            "删除后 files 表不应再有该记录"
        assert not os.path.exists(row[0]), "删除后磁盘文件应被清理"

    @allure.story("重复注册-仅一条记录")
    def test_duplicate_register_keeps_single_row(self, client, db):
        username = f"dup_{uuid.uuid4().hex[:8]}"
        payload = {"username": username, "password": "Dup@123456"}
        assert client.post("/api/register", json=payload).status_code == 201
        assert client.post("/api/register", json=payload).status_code == 409
        assert db.count("users", "username = :u", u=username) == 1, "重复注册不应产生第二条记录"
