"""边界测试:空数据、超长文件名、大小上限、特殊字符。

用例设计方法:
- 等价类 + 边界值:对"文件名长度""文件大小"两个输入维度,
  取边界值(255/256 字符、恰好 10MB/超 1 字节)验证;
- 每个边界用例都验证了对应的错误码,保证前后端约定一致。
"""
import uuid

import allure

from tests.config.settings import CONFIG


@allure.feature("边界测试")
class TestBoundary:

    @allure.story("边界-空文件内容")
    def test_upload_empty_content(self, file_api):
        resp = file_api.upload("empty.txt", b"")
        assert resp.status_code == 400, f"预期 400,实际 {resp.status_code}: {resp.text}"
        assert resp.json()["detail"]["code"] == "EMPTY_FILE"

    @allure.story("边界-空文件名")
    def test_upload_empty_filename(self, file_api):
        resp = file_api.upload("", b"content")
        assert resp.status_code == 400
        assert resp.json()["detail"]["code"] == "EMPTY_FILENAME"

    @allure.story("边界-文件名超长")
    def test_upload_too_long_filename(self, file_api):
        resp = file_api.upload("a" * 256 + ".txt", b"content")
        assert resp.status_code == 400
        assert resp.json()["detail"]["code"] == "FILENAME_TOO_LONG"

    @allure.story("边界-文件名恰好 255 字符")
    def test_upload_filename_at_max_length(self, file_api):
        filename = "f" * 251 + ".txt"  # 共 255 字符,应成功
        resp = file_api.upload(filename, b"ok")
        assert resp.status_code == 201, f"255 字符文件名应上传成功: {resp.text}"
        file_api.delete(resp.json()["data"]["file_id"])

    @allure.story("边界-文件大小恰好等于上限")
    def test_upload_file_at_size_limit(self, file_api):
        max_size = CONFIG["max_file_size"]
        resp = file_api.upload("at_limit.bin", b"0" * max_size)
        assert resp.status_code == 201, f"恰好 {max_size} 字节应上传成功: {resp.text}"
        assert resp.json()["data"]["size"] == max_size
        file_api.delete(resp.json()["data"]["file_id"])

    @allure.story("边界-文件超过上限")
    def test_upload_file_over_size_limit(self, file_api):
        max_size = CONFIG["max_file_size"]
        resp = file_api.upload("over_limit.bin", b"0" * (max_size + 1))
        assert resp.status_code == 413, f"预期 413,实际 {resp.status_code}: {resp.text}"
        assert resp.json()["detail"]["code"] == "FILE_TOO_LARGE"

    @allure.story("边界-中文与 emoji 文件名")
    def test_upload_special_chars_filename(self, file_api):
        filename = "中文 文件名_😀(1).txt"
        content = "特殊字符内容".encode("utf-8")
        resp = file_api.upload(filename, content)
        assert resp.status_code == 201, f"特殊字符文件名应上传成功: {resp.text}"
        fid = resp.json()["data"]["file_id"]
        down = file_api.download(fid)
        assert down.status_code == 200
        assert down.content == content, "下载内容应与上传一致(编码无损坏)"
        file_api.delete(fid)
