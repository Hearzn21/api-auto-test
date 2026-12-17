"""AI 模块配置:全部通过环境变量注入,严禁在代码中硬编码密钥。"""
import os

# 大模型配置(OpenAI 兼容协议,默认 DeepSeek,可换 OpenAI/通义/本地模型等)
AI_API_KEY = os.getenv("DEEPSEEK_API_KEY") or os.getenv("AI_API_KEY") or ""
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.deepseek.com")
AI_MODEL = os.getenv("AI_MODEL", "deepseek-chat")
AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "120"))
AI_MAX_TOKENS = int(os.getenv("AI_MAX_TOKENS", "4096"))
AI_TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.2"))

# 被测服务与输出目录
DEFAULT_SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8000")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
