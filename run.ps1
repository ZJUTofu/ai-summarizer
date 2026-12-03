# 启动应用。用法：.\run.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "还没有安装依赖，请先运行 .\setup.ps1" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path (Join-Path $PSScriptRoot ".env"))) {
    Write-Host "还没有 .env 文件。" -ForegroundColor Yellow
    Write-Host "请先执行： copy .env.example .env   然后填入你的 API Key"
    exit 1
}

Write-Host "启动中…… 浏览器会自动打开 http://localhost:8501" -ForegroundColor Green
Write-Host "停止：在终端按 Ctrl+C" -ForegroundColor DarkGray

& $venvPython -m streamlit run (Join-Path $PSScriptRoot "app.py")
