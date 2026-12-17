"""被测服务入口。

启动: uvicorn server.app:app --host 127.0.0.1 --port 8000
"""
import os

from fastapi import FastAPI

from .config import settings
from .database import Base, engine
from .routers import debug, files, users

# 教学项目直接在启动时建表;真实项目应使用 Alembic 做数据库迁移
Base.metadata.create_all(bind=engine)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="文件管理服务 API",
    description="接口自动化测试项目中的被测服务:提供用户注册/登录与文件上传/下载/删除能力",
    version="1.0.0",
)

app.include_router(users.router)
app.include_router(files.router)
app.include_router(debug.router)


@app.get("/health", tags=["健康检查"], summary="健康检查")
def health():
    """CI 与测试脚本通过该接口探测服务是否就绪。"""
    return {"status": "ok"}
