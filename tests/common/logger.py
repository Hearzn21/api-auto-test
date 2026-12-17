"""统一日志:同时输出到控制台与 logs/test.log。

用例失败时,结合日志中的请求/响应报文即可快速定位问题,
这是"自动识别失败接口 + 记录错误日志"的实现基础。
"""
import logging
import sys
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[2] / "logs"  # 项目根目录/logs
LOG_DIR.mkdir(exist_ok=True)

_configured: set[str] = set()


def get_logger(name: str = "api_test") -> logging.Logger:
    logger = logging.getLogger(name)
    if name in _configured:
        return logger
    _configured.add(name)
    logger.setLevel(logging.DEBUG)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s - %(message)s")
    file_handler = logging.FileHandler(LOG_DIR / "test.log", encoding="utf-8")
    file_handler.setFormatter(fmt)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(fmt)
    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger
