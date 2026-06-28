<#
.SYNOPSIS
  Instala o GuardianSOC Agent como servico Windows LOCAL.
.DESCRIPTION
  Copia agent.exe para C:\ProgramData\GuardianSOC\, registra o servico
  "GuardianSOCAgent" com sc.exe, e inicia.
.PARAMETER AgentExe
  Caminho do agent.exe (default: ..\agent-go\agent.exe).
.PARAMETER ServerUrl
  URL do servidor Core API (ex: http://soc-server:8090).
.PARAMETER ApiKey
  Chave de API (opcional — auto-registro se vazio).
.PARAMETER Channels
  Canais de log separados por espaco (default: Security System Application).
#>
param(
    [string]$AgentExe = "$PSScriptRoot\..\agent-go\agent.exe",
    [string]$ServerUrl = "http://localhost:8090",
    [string]$ApiKey = "",
    [string[]]$Channels = @("Security", "System", "Application")
)

$ErrorActionPreference = "Stop"

$svcName = "GuardianSOCAgent"
$svcDir  = "C:\ProgramData\GuardianSOC"
$svcExe  = "$svcDir\soc-agent.exe"
$svcArgs = "$($Channels -join ' ')"

Write-Host "=== GuardianSOC Windows Agent - Instalacao Local ===" -ForegroundColor Cyan

if (-not (Test-Path $AgentExe)) {
    Write-Host "[ERRO] Binario nao encontrado: $AgentExe" -ForegroundColor Red
    Write-Host "  Compile primeiro com GOOS=windows GOARCH=amd64 go build -o agent.exe ." -ForegroundColor Yellow
    exit 1
}

Write-Host "Agente:  $AgentExe" -ForegroundColor Gray
Write-Host "Destino: $svcExe" -ForegroundColor Gray
Write-Host "Server:  $ServerUrl" -ForegroundColor Gray
Write-Host "Canais:  $svcArgs" -ForegroundColor Gray

sc.exe stop $svcName 2>$null
Start-Sleep 1
sc.exe delete $svcName 2>$null
Start-Sleep 1

Write-Host ">>> Criando diretorio $svcDir ..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path $svcDir -Force | Out-Null

Write-Host ">>> Copiando binario..." -ForegroundColor Yellow
Copy-Item -Path $AgentExe -Destination $svcExe -Force
Write-Host "[OK] Copiado: $svcExe" -ForegroundColor Green

[Environment]::SetEnvironmentVariable("CORE_API_URL", $ServerUrl, "Machine")
Write-Host "[OK] CORE_API_URL = $ServerUrl" -ForegroundColor Green
if ($ApiKey) {
    [Environment]::SetEnvironmentVariable("SOC_API_KEY", $ApiKey, "Machine")
    Write-Host "[OK] SOC_API_KEY definida" -ForegroundColor Green
}

Write-Host ">>> Registrando servico Windows..." -ForegroundColor Yellow
$binPath = "`"$svcExe`" --server `"$ServerUrl`""
if ($ApiKey) { $binPath += " --api-key `"$ApiKey`"" }
sc.exe create $svcName binPath= $binPath start= auto
sc.exe description $svcName "GuardianSOC - Windows Event Log Collector"

Write-Host ">>> Iniciando servico..." -ForegroundColor Yellow
sc.exe start $svcName
Start-Sleep 2

$status = sc.exe query $svcName 2>&1 | Out-String
if ($status -match "RUNNING") {
    Write-Host "[OK] Servico GuardianSOCAgent esta RUNNING" -ForegroundColor Green
} else {
    Write-Host "[ALERTA] Status do servico:" -ForegroundColor Yellow
    Write-Host $status
}

Write-Host "`n=== Instalacao concluida ===" -ForegroundColor Cyan
Write-Host "Logs: C:\ProgramData\GuardianSOC\agent-buffer.jsonl" -ForegroundColor Gray
Write-Host "Para desinstalar: sc.exe stop $svcName; sc.exe delete $svcName" -ForegroundColor Gray
