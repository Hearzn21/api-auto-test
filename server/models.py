"""数据库表结构(SQLAlchemy ORM 模型)。"""
from sqlalchemy import BigInteger, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from .database import Base


class User(Base):
    """用户表:密码只存哈希,绝不存明文。"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class FileMeta(Base):
    """文件元数据表:文件实体存磁盘,数据库只存元信息与落盘路径。"""
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)   # 归属用户,实现权限隔离
    filename = Column(String(255), nullable=False)          # 原始文件名(≤255 字符)
    size = Column(BigInteger, nullable=False)               # 字节数
    storage_path = Column(String(512), nullable=False)      # 磁盘存储路径
    created_at = Column(DateTime, server_default=func.now())
