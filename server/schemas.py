"""请求体校验模型(Pydantic v2)。

FastAPI 基于这些模型自动校验请求体:
- 不满足 min_length / max_length 或类型错误 → 自动返回 422;
- 校验通过才进入路由函数,路由内只需处理业务逻辑。
"""
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64, description="用户名,3-64 字符")
    password: str = Field(min_length=6, max_length=64, description="密码,6-64 字符")


class LoginRequest(BaseModel):
    # 登录接口故意不做长度约束,让"账号或密码错误"统一返回 401,
    # 避免通过不同错误码向攻击者泄露"该用户名是否存在"
    username: str
    password: str
