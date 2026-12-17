"""AI 测试用例生成工具命令行入口。

用法示例:
  # 真实大模型生成(需先设置环境变量 DEEPSEEK_API_KEY)
  python -m ai.cli generate --service-url http://127.0.0.1:8000 --limit 30

  # 离线规则生成(无需 API Key,CI 演示即用此模式)
  python -m ai.cli generate --service-url http://127.0.0.1:8000 --mock --limit 30

  # 执行已生成的用例,统计有效率
  python -m ai.cli run --service-url http://127.0.0.1:8000 --cases ai/data/generated_cases.json

  # 一键:生成 + 执行
  python -m ai.cli all --service-url http://127.0.0.1:8000 --mock
"""
import argparse
import json
import os
import sys

from ai.config import DEFAULT_SERVICE_URL, OUTPUT_DIR
from ai.generator import AITestCaseGenerator
from ai.llm_client import LlmClient, MockLlmClient
from ai.runner import CaseRunner

GENERATED_FILE = os.path.join(OUTPUT_DIR, "generated_cases.json")
REPORT_FILE = os.path.join(OUTPUT_DIR, "run_report.json")


def _print_cases(cases: list, rejected: list, output: str, meta: dict):
    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(cases, f, ensure_ascii=False, indent=2)
    mode = "大模型" if meta.get("llm") == "llm" else "离线规则"
    print(f"[生成] 模式={mode} 原始={meta.get('raw_count')} 条 有效={len(cases)} 条 拒绝={len(rejected)} 条")
    for item in rejected:
        print(f"  - 拒绝 {item.get('case')}: {'; '.join(item.get('reasons', []))}")
    print(f"[生成] 已保存: {output}")


def cmd_generate(args) -> int:
    llm = MockLlmClient() if args.mock else LlmClient()
    generator = AITestCaseGenerator(llm, args.service_url)
    valid, rejected, meta = generator.generate(limit=args.limit)
    _print_cases(valid, rejected, args.output, meta)
    return 0


def cmd_run(args) -> int:
    with open(args.cases, encoding="utf-8") as f:
        cases = json.load(f)
    print(f"[执行] 用例数: {len(cases)}")
    report = CaseRunner(cases, args.service_url).run()
    for r in report["results"]:
        mark = "PASS" if r["result"] == "PASS" else "FAIL"
        print(f"  [{mark}] {r['id']} {r['name']:<20} expected={r['expected']} actual={r['actual']} {r['detail']}")
    print(f"[结果] 用例有效率: {report['pass_rate']} ({report['passed']}/{report['total']})")
    os.makedirs(os.path.dirname(REPORT_FILE), exist_ok=True)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"[结果] 报告已保存: {REPORT_FILE}")
    return 0


def cmd_all(args) -> int:
    code = cmd_generate(args)
    if code != 0:
        return code
    args.cases = args.output
    return cmd_run(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai.cli", description="AI 测试用例自动生成工具")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, handler, extra in (
        ("generate", cmd_generate, "生成测试用例"),
        ("run", cmd_run, "执行用例并统计有效率"),
        ("all", cmd_all, "生成 + 执行"),
    ):
        p = sub.add_parser(name, help=extra)
        p.set_defaults(handler=handler)
        p.add_argument("--service-url", default=DEFAULT_SERVICE_URL, help="被测服务地址(含端口)")
        if name in ("generate", "all"):
            p.add_argument("--mock", action="store_true", help="离线规则生成模式(无需 API Key)")
            p.add_argument("--limit", type=int, default=30, help="最大生成条数")
            p.add_argument("--output", default=GENERATED_FILE, help="用例输出文件路径")
        else:
            p.add_argument("--cases", default=GENERATED_FILE, help="用例文件路径")
    return parser


def main(argv=None) -> int:
    # Windows 控制台默认 GBK 编码,强制 UTF-8 输出并容错,避免特殊字符导致崩溃
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
