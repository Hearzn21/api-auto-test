"""配置加载:yaml 文件 + 环境变量覆盖,支撑多环境运行。"""
import os
from pathlib import Path

import yaml

_CONFIG_PATH = Path(__file__).resolve().parent / "config.yaml"


def load_config(env: str | None = None) -> dict:
    env = env or os.getenv("TEST_ENV", "default")
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    cfg = dict(data.get("default", {}))
    cfg.update(data.get(env, {}) or {})
    # 环境变量覆盖(CI 中注入 MySQL 连接串与真实服务地址)
    if os.getenv("BASE_URL"):
        cfg["base_url"] = os.getenv("BASE_URL")
    if os.getenv("TEST_DB_URL"):
        cfg["db_url"] = os.getenv("TEST_DB_URL")
    return cfg


CONFIG = load_config()
