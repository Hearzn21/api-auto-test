"""认证依赖:从请求头解析 Bearer Token 并返回当前用户 ID。"""
from fastapi import Header, HTTPException


def get_current_user_id(authorization: str | None = Header(default=None)) -> int:
    """路由依赖:未携带或无效 token 一律返回 401,校验通过返回 user_id。"""
    from .security import decode_token

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"code": "NO_TOKEN", "message": "缺少认证令牌"})
    user_id = decode_token(authorization[len("Bearer "):])
    if user_id is None:
        raise HTTPException(status_code=401, detail={"code": "INVALID_TOKEN", "message": "令牌无效或已过期"})
    return user_id
