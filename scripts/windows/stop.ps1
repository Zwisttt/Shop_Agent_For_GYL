$ErrorActionPreference = "SilentlyContinue"
$services = @(
    @{ Port = 3000; Url = "http://127.0.0.1:3000"; Pattern = "宫延楼" },
    @{ Port = 8000; Url = "http://127.0.0.1:8000/api/health"; Pattern = '"status":"ok"' }
)
$processIds = @()

foreach ($service in $services) {
    $listeners = Get-NetTCPConnection -LocalPort $service.Port -State Listen
    if (-not $listeners) {
        continue
    }
    $response = $null
    $response = Invoke-WebRequest -Uri $service.Url -UseBasicParsing -TimeoutSec 2
    if (-not $response -or $response.StatusCode -ne 200 -or $response.Content -notmatch $service.Pattern) {
        Write-Warning "端口 $($service.Port) 由其他软件占用，未停止该进程。"
        continue
    }
    $processIds += $listeners |
        Select-Object -ExpandProperty OwningProcess
}

$processIds = $processIds | Sort-Object -Unique
if (-not $processIds) {
    Write-Host "没有检测到正在运行的本地服务。"
    exit 0
}

foreach ($processId in $processIds) {
    Stop-Process -Id $processId -Force
    Write-Host "已停止进程 $processId"
}

Write-Host "门店超级 AI 系统已停止。"
