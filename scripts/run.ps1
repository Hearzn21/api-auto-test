# ============================================================
# Windows 一键执行脚本(在项目根目录运行: powershell -File scripts\run.ps1)
# 流程: 建虚拟环境 → 装依赖 → 后台启动被测服务 → 健康检查 → 执行全部测试
# 要求: 已安装 Python 3.10+(安装时勾选 Add to PATH)
# ============================================================
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "[1/4] 准备虚拟环境 ..."
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt

Write-Host "[2/4] 启动被测服务(127.0.0.1:8000)..."
$proc = Start-Process -FilePath (Join-Path $Root ".venv\Scripts\python.exe") `
    -ArgumentList "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $Root -PassThru -WindowStyle Hidden

try {
    Write-Host "[3/4] 等待服务就绪 ..."
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        try {
            $r = Invoke-WebRequest "http://127.0.0.1:8000/health" -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $ready = $true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw "被测服务未在 30 秒内就绪,请检查 8000 端口是否被占用" }

    Write-Host "[4/4] 执行测试 ..."
    & ".venv\Scripts\python.exe" -m pytest
    Write-Host "测试完成!Allure 结果在 allure-results 目录,生成报告方法见 README"
} finally {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}
