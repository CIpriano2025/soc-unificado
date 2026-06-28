<#
.SYNOPSIS
  Instala o GuardianSOC Agent em máquinas Windows via WinRM.
.DESCRIPTION
  Copia o binário, cria diretório C:\ProgramData\GuardianSOC,
  registra o serviço Windows "GuardianSOCAgent" e inicia.
.PARAMETER Targets
  Lista de hostnames ou IPs Windows (ex: @('PC01', '192.168.2.50')).
.PARAMETER ServerUrl
  URL do servidor Core API (ex: http://soc-server:8090).
.PARAMETER ApiKey
  Chave de API do agente (opcional — auto-registro se vazio).
.PARAMETER AgentExe
  Caminho local do binário soc-agent-windows.exe.
.PARAMETER Channels
  Canais de log do Windows Event Log (default: Security,System,Application).
.EXAMPLE
  .\install-windows-agent.ps1 -Targets PC01,PC02 -ServerUrl http://soc-server:8090
#>
param(
    [Parameter(Mandatory = $true)]
    [string[]]$Targets,

    [Parameter(Mandatory = $true)]
    [string]$ServerUrl,

    [string]$ApiKey = "",

    [string]$AgentExe = "$PSScriptRoot\..\dist\soc-agent-windows.exe",

    [string]$Channels = "Security,System,Application"
)

$ErrorActionPreference = "Stop"

$svcName = "GuardianSOCAgent"
$svcDir  = "C:\ProgramData\GuardianSOC"
$svcPath = "$svcDir\soc-agent.exe"

Write-Host "=== GuardianSOC Windows Agent Install ===" -ForegroundColor Cyan
Write-Host "Server: $ServerUrl" -ForegroundColor Gray
Write-Host "Agent:  $AgentExe" -ForegroundColor Gray

if (-not (Test-Path $AgentExe)) {
    Write-Host "[ERRO] Binario nao encontrado: $AgentExe" -ForegroundColor Red
    Write-Host "  Compile com: cd agent-go; `$env:GOOS='windows'; `$env:GOARCH='amd64'; go build -o ..\dist\soc-agent-windows.exe ." -ForegroundColor Yellow
    exit 1
}

foreach ($t in $Targets) {
    Write-Host "`n>>> Instalando em $t..." -ForegroundColor Yellow

    try {
        if (-not (Test-WSMan $t 2>$null)) {
            Write-Host "[ERRO] WinRM nao disponivel em $t" -ForegroundColor Red
            continue
        }
    } catch {
        Write-Host "[ERRO] Falha ao conectar WinRM em $t: $_" -ForegroundColor Red
        continue
    }

    try {
        $s = New-PSSession -ComputerName $t -ErrorAction Stop

        # Create dir
        Invoke-Command -Session $s -ScriptBlock {
            param($d) New-Item -ItemType Directory -Path $d -Force | Out-Null
        } -ArgumentList $svcDir

        # Copy binary
        Copy-Item -Path $AgentExe -Destination $svcPath -ToSession $s -Force

        # Install/restart service
        Invoke-Command -Session $s -ScriptBlock {
            param($svc, $bin, $srvUrl, $key, $chans)

            sc.exe stop $svc 2>$null
            sc.exe delete $svc 2>$null
            Start-Sleep 1

            $binPath = "`"$bin`" --server `"$srvUrl`""
            if ($key) { $binPath += " --api-key `"$key`"" }
            sc.exe create $svc binPath= $binPath start= auto
            sc.exe description $svc "GuardianSOC - Windows Event Log Collector"

            [Environment]::SetEnvironmentVariable("CORE_API_URL", $srvUrl, "Machine")
            if ($key) { [Environment]::SetEnvironmentVariable("SOC_API_KEY", $key, "Machine") }

            sc.exe start $svc
            Start-Sleep 2

            $q = sc.exe query $svc
            Write-Host "[OK] $svc em $env:COMPUTERNAME: $q"
        } -ArgumentList $svcName, $svcPath, $ServerUrl, $ApiKey, $Channels

        Remove-PSSession $s
        Write-Host "[OK] Agente instalado em $t" -ForegroundColor Green

    } catch {
        Write-Host "[ERRO] Excecao em $t : $_" -ForegroundColor Red
    }
}
