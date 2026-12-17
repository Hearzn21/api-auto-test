"""全局配置:环境变量优先,默认值保证本地零配置即可运行。

本地开发默认使用 SQLite(无需安装任何数据库);
CI 流水线通过 DATABASE_URL 注入 MySQL 连接串,代码零改动切换。
"""
import os


class Settings:
    # 数据库连接串:默认 SQLite;切换 MySQL 示例:
    # mysql+pymysql://root:password@127.0.0.1:3306/file_service
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./file_service.db")

    # JWT 签名密钥与有效期(生产环境必须通过环境变量注入强密钥)
    JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-please-change")
    JWT_ALGORITHM = "HS256"
    TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", "60"))

    # 单文件上传上限(字节),默认 10MB;边界测试依赖该值,
    # 如需修改请同步修改 tests/config/config.yaml 中的 max_file_size
    MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(10 * 1024 * 1024)))

    # 上传文件落盘目录(转绝对路径,保证测试断言磁盘文件时路径一致)
    UPLOAD_DIR = os.path.abspath(os.getenv("UPLOAD_DIR", "./uploads"))

    # 调试慢接口默认睡眠秒数(用于测试客户端的超时处理能力)
    SLOW_SECONDS = float(os.getenv("SLOW_SECONDS", "5"))


settings = Settings()
