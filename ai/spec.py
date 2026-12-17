"""OpenAPI 规范加载与摘要:把规范压缩成适合塞进提示词的文本。"""
import json

import requests


def load_spec(service_url: str, timeout: int = 10) -> dict:
    """从运行中的 FastAPI 服务拉取 OpenAPI 规范(/openapi.json)。"""
    url = service_url.rstrip("/") + "/openapi.json"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def summarize_spec(spec: dict, max_entries: int = 60) -> str:
    """把 OpenAPI 规范摘要为一行一个接口的文本,控制提示词长度。"""
    lines = []
    for path, operations in (spec.get("paths") or {}).items():
        for method, op in operations.items():
            params = [p.get("name") for p in op.get("parameters", [])]
            body = ""
            request_body = op.get("requestBody")
            if request_body:
                schema = request_body.get("content", {}).get("application/json", {}).get("schema", {})
                body = json.dumps(schema, ensure_ascii=False)[:160]
            responses = sorted(op.get("responses", {}).keys())
            lines.append(
                f"{method.upper()} {path} | params={params} | body={body} | responses={responses}"
            )
    return "\n".join(lines[:max_entries])
