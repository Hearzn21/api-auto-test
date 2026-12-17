"""调试路由:专门用于异常测试场景。

说明:这两个接口只存在于测试环境,用于验证客户端的
超时处理能力与服务端 500 异常处理,生产环境不应存在。
"""
import time

from fastapi import APIRouter

from ..config import settings

router = APIRouter(prefix="/api/debug", tags=["调试接口"])


@router.get("/slow", summary="慢接口(测客户端超时)")
def slow(seconds: float | None = None):
    time.sleep(seconds if seconds is not None else settings.SLOW_SECONDS)
    return {"code": 0, "message": "slow ok"}


@router.get("/error", summary="模拟服务端 500")
def error():
    raise RuntimeError("模拟服务端内部错误")
