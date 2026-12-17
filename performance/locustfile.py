"""接口性能压测脚本(Locust)。

启动 Web UI: locust -f performance/locustfile.py --host http://127.0.0.1:8000
无界面冒烟: locust -f performance/locustfile.py --headless -u 10 -r 10 -t 30s --host http://127.0.0.1:8000

每个虚拟用户启动时(on_start)先注册并登录,拿到 token 后
按权重循环执行上传/列表/下载/删除,模拟真实用户行为。
"""
import random
import uuid

from locust import HttpUser, between, task


class FileServiceUser(HttpUser):
    wait_time = between(1, 2)  # 任务之间等待 1~2 秒,模拟真实用户节奏

    def on_start(self):
        """用户启动:注册唯一账号并登录,后续请求自动携带 token。"""
        self.username = f"perf_{uuid.uuid4().hex[:8]}"
        self.client.post("/api/register", json={"username": self.username, "password": "Perf@123456"})
        resp = self.client.post("/api/login", json={"username": self.username, "password": "Perf@123456"})
        self.token = resp.json()["data"]["token"]
        self.client.headers.update({"Authorization": f"Bearer {self.token}"})

    @task(3)  # 权重 3:上传为主场景
    def upload_file(self):
        content = bytes(random.getrandbits(8) for _ in range(1024))  # 1KB 随机内容
        self.client.post("/api/files/upload",
                         files={"file": (f"perf_{uuid.uuid4().hex[:8]}.bin", content)})

    @task(2)  # 权重 2
    def list_files(self):
        self.client.get("/api/files/list")

    @task(1)
    def download_file(self):
        resp = self.client.get("/api/files/list")
        items = resp.json().get("data", [])
        if items:
            self.client.get(f"/api/files/download/{items[0]['file_id']}")

    @task(1)
    def delete_file(self):
        """下载与删除保持平衡,避免压测期间磁盘无限增长。"""
        resp = self.client.get("/api/files/list")
        items = resp.json().get("data", [])
        if items:
            self.client.delete(f"/api/files/{items[0]['file_id']}")
