"""数据库断言助手。

通过与被测服务相同的连接串直接查库,验证"接口操作后
数据库数据是否与预期一致"。SQLite 与 MySQL 共用一套 SQL,
由 SQLAlchemy 屏蔽方言差异。
"""
from sqlalchemy import create_engine, text

from tests.config.settings import CONFIG


class DbHelper:
    def __init__(self, db_url: str | None = None):
        db_url = db_url or CONFIG["db_url"]
        connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
        self.engine = create_engine(db_url, connect_args=connect_args, pool_pre_ping=True)

    def query_one(self, sql: str, **params):
        """查询单行,无结果返回 None。"""
        with self.engine.connect() as conn:
            result = conn.execute(text(sql), params)
            return result.fetchone()

    def query_all(self, sql: str, **params):
        """查询全部行。"""
        with self.engine.connect() as conn:
            result = conn.execute(text(sql), params)
            return result.fetchall()

    def count(self, table: str, where: str = "1=1", **params) -> int:
        """统计行数,例如 count('users', 'username = :u', u='tom')。"""
        row = self.query_one(f"SELECT COUNT(*) AS c FROM {table} WHERE {where}", **params)
        return int(row[0])
