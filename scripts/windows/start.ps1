$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor DarkGreen
Write-Host " 宫延楼 · 门店超级 AI 系统（Windows）" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor DarkGreen

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

function Test-Python {
    try {
        $result = & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Test-Node {
    try {
        & node -e "const [a,b]=process.versions.node.split('.').map(Number); process.exit(a>22||(a===22&&b>=13)?0:1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Ensure-Winget {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        return
    }
    Start-Process "ms-windows-store://pdp/?ProductId=9NBLGGH4NNS1"
    throw "未检测到 winget。已打开 Microsoft Store，请安装“应用安装程序”后重新双击启动。"
}

if (-not (Test-Python)) {
    Ensure-Winget
    Write-Host "正在安装 Python 3.13…" -ForegroundColor Yellow
    winget install --id Python.Python.3.13 -e --source winget --silent --accept-package-agreements --accept-source-agreements
    Refresh-Path
}

if (-not (Test-Node)) {
    Ensure-Winget
    Write-Host "正在安装 Node.js LTS…" -ForegroundColor Yellow
    winget install --id OpenJS.NodeJS.LTS -e --source winget --silent --accept-package-agreements --accept-source-agreements
    Refresh-Path
}

if (-not (Test-Python)) {
    throw "Python 安装后仍不可用，请重启电脑后再次双击启动。"
}
if (-not (Test-Node)) {
    throw "Node.js 安装后仍不可用，请重启电脑后再次双击启动。"
}

& python (Join-Path $Root "scripts\launcher.py")
exit $LASTEXITCODE

