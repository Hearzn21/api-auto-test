"""密码哈希与 JWT 令牌。

- 密码哈希:使用标准库 pbkdf2_hmac(sha256, 10 万次迭代),零第三方依赖,
  教学演示足够安全;生产环境建议升级为 bcrypt / argon2。
- JWT:HS256 签名,payload 中携带 user_id 与过期时间。
"""
import hashlib
import hmac
import os
import time

import jwt

from .config import settings

_PBKDF2_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """生成 'pbkdf2$<盐的十六进制>$<哈希的十六进制>' 格式的密码哈希。"""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """校验密码与存储哈希是否匹配(常量时间比较,防时序攻击)。"""
    try:
        _, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), _PBKDF2_ITERATIONS
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def create_token(user_id: int) -> str:
    """为用户签发 JWT。"""
    payload = {"user_id": user_id, "exp": time.time() + settings.TOKEN_EXPIRE_MINUTES * 60}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str):
    """解析 JWT,成功返回 user_id,失败(无效/过期/篡改)返回 None。"""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("user_id")
    except jwt.PyJWTError:
        return None
