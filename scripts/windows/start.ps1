$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $Root

Write-Host "==========================================================" -ForegroundColor DarkGreen
Write-Host " GYL Store Super AI System (Windows)" -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor DarkGreen

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

function Get-PythonCommand {
    foreach ($commandName in @("python", "py")) {
        if (-not (Get-Command $commandName -ErrorAction SilentlyContinue)) {
            continue
        }
        try {
            if ($commandName -eq "py") {
                $versionText = & py -3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>$null
            } else {
                $versionText = & python -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>$null
            }
            if ($LASTEXITCODE -eq 0 -and [version](([string]$versionText).Trim()) -ge [version]"3.11") {
                return $commandName
            }
        } catch {
            continue
        }
    }
    return $null
}

function Test-Node {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        return $false
    }
    try {
        $versionText = & node -p 'process.versions.node' 2>$null
        return $LASTEXITCODE -eq 0 -and [version](([string]$versionText).Trim()) -ge [version]"22.13"
    } catch {
        return $false
    }
}

function Ensure-Winget {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        return
    }
    Start-Process "ms-windows-store://pdp/?ProductId=9NBLGGH4NNS1"
    throw "winget is missing. Install App Installer from Microsoft Store, then run this launcher again."
}

$PythonCommand = Get-PythonCommand
if (-not $PythonCommand) {
    Ensure-Winget
    Write-Host "Installing Python 3.13..." -ForegroundColor Yellow
    & winget install --id Python.Python.3.13 -e --source winget --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "Python installation failed with exit code $LASTEXITCODE."
    }
    Refresh-Path
    $PythonCommand = Get-PythonCommand
}

if (-not (Test-Node)) {
    Ensure-Winget
    Write-Host "Installing Node.js LTS..." -ForegroundColor Yellow
    & winget install --id OpenJS.NodeJS.LTS -e --source winget --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "Node.js installation failed with exit code $LASTEXITCODE."
    }
    Refresh-Path
}

if (-not $PythonCommand) {
    throw "Python is still unavailable. Restart Windows and run this launcher again."
}
if (-not (Test-Node)) {
    throw "Node.js is still unavailable. Restart Windows and run this launcher again."
}

if ($PythonCommand -eq "py") {
    & py -3 (Join-Path $Root "scripts\launcher.py")
} else {
    & python (Join-Path $Root "scripts\launcher.py")
}
exit $LASTEXITCODE
