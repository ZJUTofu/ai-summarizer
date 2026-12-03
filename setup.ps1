# 一键安装依赖。只需要运行一次。
# 用法：右键"使用 PowerShell 运行"，或在项目目录执行 .\setup.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$index = "https://mirrors.aliyun.com/pypi/simple/"

function Find-Python {
    foreach ($name in @("py", "python")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    throw "没找到 Python。请先安装 Python 3.11+：https://www.python.org/downloads/  （安装时勾选 Add to PATH）"
}

$python = Find-Python
Write-Host "使用 Python：$python" -ForegroundColor Cyan

& $python -c "import sys; assert sys.version_info >= (3, 11), '需要 3.11 或更高版本'; print('版本检查通过：', sys.version.split()[0])"

if (-not (Test-Path ".venv")) {
    Write-Host "创建虚拟环境 .venv ..." -ForegroundColor Cyan
    & $python -m venv .venv
}

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "升级 pip ..." -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip -i $index
Write-Host "安装项目依赖 ..." -ForegroundColor Cyan
& $venvPython -m pip install -r (Join-Path $PSScriptRoot "requirements.txt") -i $index

Write-Host ""
Write-Host "安装完成。接下来：" -ForegroundColor Green
Write-Host "  1) 如果没有 .env：copy .env.example .env  然后填入 API Key"
Write-Host "  2) 运行 .\run.ps1 启动"
