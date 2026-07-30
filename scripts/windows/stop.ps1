$ErrorActionPreference = "SilentlyContinue"
$services = @(
    @{ Port = 3000; Url = "http://127.0.0.1:3000"; Marker = "gyl-store-ai-system" },
    @{ Port = 8000; Url = "http://127.0.0.1:8000/api/health"; Marker = '"status":"ok"' }
)
$processIds = @()

foreach ($service in $services) {
    $listeners = Get-NetTCPConnection -LocalPort $service.Port -State Listen
    if (-not $listeners) {
        continue
    }
    $response = $null
    $response = Invoke-WebRequest -Uri $service.Url -UseBasicParsing -TimeoutSec 2
    if (-not $response -or $response.StatusCode -ne 200 -or -not ([string]$response.Content).Contains([string]$service.Marker)) {
        Write-Warning "Port $($service.Port) belongs to another application. It was not stopped."
        continue
    }
    $processIds += $listeners |
        Select-Object -ExpandProperty OwningProcess
}

$processIds = $processIds | Sort-Object -Unique
if (-not $processIds) {
    Write-Host "No running GYL local services were detected."
    exit 0
}

foreach ($processId in $processIds) {
    Stop-Process -Id $processId -Force
    Write-Host "Stopped process $processId"
}

Write-Host "GYL Store Super AI System has stopped."
