"""用例生成器:加载规范 → 大模型生成(或规则降级)→ 结构校验 → 输出。"""
import json
import re

from ai.llm_client import LlmClient, MockLlmClient
from ai.prompts import RETRY_PROMPT_TEMPLATE, SYSTEM_PROMPT, build_user_prompt
from ai.spec import load_spec, summarize_spec

VALID_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}


def parse_json_array(text: str) -> list:
    """从 LLM 输出中稳健提取 JSON 数组:容忍 markdown 代码块与前后多余文字。"""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("["), cleaned.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("输出中未找到 JSON 数组")
    data = json.loads(cleaned[start:end + 1])
    if not isinstance(data, list):
        raise ValueError("输出不是 JSON 数组")
    return data


def _find_spec_path(paths: set, base_path: str) -> str | None:
    """把用例路径匹配到规范路径:支持 {param} 模板与占位符路径。"""
    if base_path in paths:
        return base_path
    for spec_path in paths:
        pattern = re.sub(r"\{[^}]+\}", "[^/]+", spec_path)
        if re.fullmatch(pattern, base_path):
            return spec_path
    return None


class AITestCaseGenerator:
    def __init__(self, llm, service_url: str):
        self.llm = llm
        self.service_url = service_url.rstrip("/")

    def generate(self, limit: int = 30):
        """生成用例,返回 (有效用例列表, 被拒绝用例列表, 元信息)。"""
        spec = load_spec(self.service_url)

        if isinstance(self.llm, MockLlmClient):
            raw_cases = self.llm.build_cases(spec)
            llm_used = "rule(mock)"
        else:
            summary = summarize_spec(spec)
            raw = self.llm.chat(SYSTEM_PROMPT, build_user_prompt(summary, limit))
            try:
                raw_cases = parse_json_array(raw)
            except ValueError as exc:
                # 解析失败重试一次:明确要求只输出 JSON
                raw2 = self.llm.chat(SYSTEM_PROMPT, RETRY_PROMPT_TEMPLATE.format(error=exc))
                raw_cases = parse_json_array(raw2)
            llm_used = "llm"

        raw_cases = raw_cases[:limit]
        valid, rejected = self._validate(raw_cases, spec)
        return valid, rejected, {"llm": llm_used, "raw_count": len(raw_cases)}

    def _validate(self, cases: list, spec: dict) -> tuple:
        """结构校验:字段完整性、方法与路径合法性;非法用例拒绝并记录原因。"""
        paths = set((spec.get("paths") or {}).keys())
        valid, rejected = [], []
        for case in cases:
            reasons = []
            if not isinstance(case, dict):
                rejected.append({"case": None, "reasons": ["非 JSON 对象"]})
                continue
            for key in ("id", "name", "method", "path", "expected_status"):
                if key not in case:
                    reasons.append(f"缺少字段 {key}")
            method = str(case.get("method", "")).upper()
            if method not in VALID_METHODS:
                reasons.append(f"非法方法 {method}")
            if not isinstance(case.get("expected_status"), int) or not 100 <= case.get("expected_status", 0) <= 599:
                reasons.append("expected_status 非法")
            path = str(case.get("path", ""))
            base_path = path.split("?")[0]
            spec_path = _find_spec_path(paths, base_path)
            if spec_path is None:
                if case.get("expected_status") != 404:  # 404 用例允许使用不存在路由
                    reasons.append(f"路径不在规范中: {path}")
            elif method not in {m.upper() for m in spec["paths"][spec_path]}:
                if case.get("expected_status") != 405:  # 405 用例允许方法不匹配
                    reasons.append(f"方法不匹配: {method} {path}")
            if reasons:
                rejected.append({"case": case.get("id"), "reasons": reasons})
            else:
                valid.append(case)
        return valid, rejected
