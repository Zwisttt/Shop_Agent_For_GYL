param(
    [switch]$CheckOnly,
    [switch]$SmokeTest
)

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

function Add-DirectoryToPath {
    param([string]$Directory)
    if (-not $Directory) {
        return
    }
    if (($env:Path -split ";") -notcontains $Directory) {
        $env:Path = "$Directory;$env:Path"
    }
}

function Test-PythonExecutable {
    param([string]$Executable)
    if (-not $Executable -or -not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        return $false
    }
    try {
        $versionText = & $Executable -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>$null
        return $LASTEXITCODE -eq 0 -and [version](([string]$versionText).Trim()) -ge [version]"3.11"
    } catch {
        return $false
    }
}

function Resolve-PythonExecutable {
    $candidates = New-Object System.Collections.Generic.List[string]

    $pythonCommands = @(Get-Command python.exe -All -ErrorAction SilentlyContinue)
    foreach ($pythonCommand in $pythonCommands) {
        if ($pythonCommand.Source -and $pythonCommand.Source -notlike "*\WindowsApps\*") {
            [void]$candidates.Add($pythonCommand.Source)
        }
    }

    $pyCommands = @(Get-Command py.exe -All -ErrorAction SilentlyContinue)
    foreach ($pyCommand in $pyCommands) {
        try {
            $pyExecutable = & $pyCommand.Source -3 -c 'import sys; print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $pyExecutable) {
                [void]$candidates.Add(([string]$pyExecutable).Trim())
                break
            }
        } catch {
        }
    }

    $patterns = @()
    if ($env:LOCALAPPDATA) {
        $patterns += (Join-Path $env:LOCALAPPDATA "Programs\Python\Python*\python.exe")
    }
    if ($env:ProgramFiles) {
        $patterns += (Join-Path $env:ProgramFiles "Python*\python.exe")
    }
    if (${env:ProgramFiles(x86)}) {
        $patterns += (Join-Path ${env:ProgramFiles(x86)} "Python*\python.exe")
    }

    $registryPatterns = @(
        "HKCU:\Software\Python\PythonCore\*\InstallPath",
        "HKLM:\Software\Python\PythonCore\*\InstallPath",
        "HKLM:\Software\WOW6432Node\Python\PythonCore\*\InstallPath"
    )
    foreach ($registryPattern in $registryPatterns) {
        $installKeys = @(Get-Item -Path $registryPattern -ErrorAction SilentlyContinue)
        foreach ($installKey in $installKeys) {
            $installDirectory = [string]$installKey.GetValue("")
            if ($installDirectory) {
                [void]$candidates.Add((Join-Path $installDirectory "python.exe"))
            }
        }
    }

    foreach ($pattern in $patterns) {
        $matches = Get-ChildItem -Path $pattern -File -ErrorAction SilentlyContinue |
            Sort-Object -Property FullName -Descending
        foreach ($match in $matches) {
            [void]$candidates.Add($match.FullName)
        }
    }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-PythonExecutable $candidate) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }
    return $null
}

function Test-NodeExecutable {
    param([string]$Executable)
    if (-not $Executable -or -not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        return $false
    }
    try {
        $versionText = & $Executable -p 'process.versions.node' 2>$null
        return $LASTEXITCODE -eq 0 -and [version](([string]$versionText).Trim()) -ge [version]"22.13"
    } catch {
        return $false
    }
}

function Resolve-NodeExecutable {
    $candidates = New-Object System.Collections.Generic.List[string]
    $nodeCommands = @(Get-Command node.exe -All -ErrorAction SilentlyContinue)
    foreach ($nodeCommand in $nodeCommands) {
        if ($nodeCommand.Source) {
            [void]$candidates.Add($nodeCommand.Source)
        }
    }
    if ($env:ProgramFiles) {
        [void]$candidates.Add((Join-Path $env:ProgramFiles "nodejs\node.exe"))
    }
    if (${env:ProgramFiles(x86)}) {
        [void]$candidates.Add((Join-Path ${env:ProgramFiles(x86)} "nodejs\node.exe"))
    }
    if ($env:LOCALAPPDATA) {
        [void]$candidates.Add((Join-Path $env:LOCALAPPDATA "Programs\nodejs\node.exe"))
    }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-NodeExecutable $candidate) {
            return (Resolve-Path -LiteralPath $candidate).Path
        }
    }
    return $null
}

function Ensure-Winget {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        return
    }
    Start-Process "ms-windows-store://pdp/?ProductId=9NBLGGH4NNS1"
    throw "winget is missing. Install App Installer from Microsoft Store, then run this launcher again."
}

$PythonExecutable = Resolve-PythonExecutable
if (-not $PythonExecutable) {
    Ensure-Winget
    Write-Host "Installing or locating Python 3.13..." -ForegroundColor Yellow
    & winget install --id Python.Python.3.13 -e --source winget --silent --accept-package-agreements --accept-source-agreements
    $pythonInstallExit = $LASTEXITCODE
    Refresh-Path
    $PythonExecutable = Resolve-PythonExecutable

    if (-not $PythonExecutable) {
        Write-Host "Repairing the existing Python installation..." -ForegroundColor Yellow
        & winget install --id Python.Python.3.13 -e --source winget --silent --force --accept-package-agreements --accept-source-agreements
        $pythonRepairExit = $LASTEXITCODE
        Refresh-Path
        $PythonExecutable = Resolve-PythonExecutable
    } else {
        $pythonRepairExit = 0
    }

    if (-not $PythonExecutable) {
        throw "Python 3.11+ could not be located. winget exit codes: install=$pythonInstallExit repair=$pythonRepairExit. Restart Windows and run this launcher again."
    }
}

$NodeExecutable = Resolve-NodeExecutable
if (-not $NodeExecutable) {
    Ensure-Winget
    Write-Host "Installing or locating Node.js LTS..." -ForegroundColor Yellow
    & winget install --id OpenJS.NodeJS.LTS -e --source winget --silent --accept-package-agreements --accept-source-agreements
    $nodeInstallExit = $LASTEXITCODE
    Refresh-Path
    $NodeExecutable = Resolve-NodeExecutable

    if (-not $NodeExecutable) {
        Write-Host "Repairing the existing Node.js installation..." -ForegroundColor Yellow
        & winget install --id OpenJS.NodeJS.LTS -e --source winget --silent --force --accept-package-agreements --accept-source-agreements
        $nodeRepairExit = $LASTEXITCODE
        Refresh-Path
        $NodeExecutable = Resolve-NodeExecutable
    } else {
        $nodeRepairExit = 0
    }

    if (-not $NodeExecutable) {
        throw "Node.js 22.13+ could not be located. winget exit codes: install=$nodeInstallExit repair=$nodeRepairExit. Restart Windows and run this launcher again."
    }
}

Add-DirectoryToPath (Split-Path -Parent $NodeExecutable)
Write-Host "Python: $PythonExecutable" -ForegroundColor DarkGray
Write-Host "Node.js: $NodeExecutable" -ForegroundColor DarkGray

if ($CheckOnly) {
    Write-Host "Windows launcher preflight check passed." -ForegroundColor Green
    exit 0
}

if ($SmokeTest) {
    & $PythonExecutable (Join-Path $Root "scripts\launcher.py") --smoke-test
} else {
    & $PythonExecutable (Join-Path $Root "scripts\launcher.py")
}
exit $LASTEXITCODE
