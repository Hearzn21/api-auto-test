#!/usr/bin/env bash
# ============================================================
# Linux 一键执行脚本
# 用法: bash scripts/run.sh
# 流程: 建虚拟环境 → 装依赖 → 后台启动被测服务 → 健康检查
#       → 执行全部测试 → 生成 Allure 报告
# 依赖: python3、curl;报告生成需额外安装 allure 命令行(见 README)
# ============================================================
set -e
cd "$(dirname "$0")/.."

echo "[1/5] 创建虚拟环境 ..."
python3 -m venv .venv
source .venv/bin/activate

echo "[2/5] 安装依赖 ..."
pip install -r requirements.txt

echo "[3/5] 启动被测服务(127.0.0.1:8000)..."
nohup uvicorn server.app:app --host 127.0.0.1 --port 8000 > server.log 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null || true' EXIT

echo "[4/5] 等待服务就绪 ..."
for i in $(seq 1 30); do
  curl -sf http://127.0.0.1:8000/health > /dev/null && break
  sleep 1
done
curl -sf http://127.0.0.1:8000/health > /dev/null || { echo "服务启动失败,详见 server.log"; exit 1; }

echo "[5/5] 执行测试 ..."
TEST_EXIT=0
pytest || TEST_EXIT=$?

if command -v allure > /dev/null 2>&1; then
  allure generate allure-results -o allure-report --clean
  echo "Allure 报告已生成: allure-report/(运行 'allure open allure-report' 查看)"
else
  echo "未安装 allure 命令行,已跳过报告生成;安装方法见 README"
fi
exit $TEST_EXIT
