param(
    [string]$Host = "",
    [string]$User = "root",
    [string]$Key = "$PSScriptRoot\..\.ssh\debian_key",
    [string]$APIKey = $env:SOC_API_KEY,
    [string]$CoreApiUrl = "http://localhost:8090",
    [switch]$Fast,
    [switch]$BuildWindows
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Resolve-Path "$PSScriptRoot\.."

Write-Host "=== GuardianSOC Deploy ===" -ForegroundColor Cyan
Write-Host "Host: $Host" -ForegroundColor Gray

function Run {
    Write-Host "`n>>> $args" -ForegroundColor Yellow
}

# 1. Build Go binaries (linux/amd64 cross-compile)
Run "Build core-api-go (linux/amd64)..."
Push-Location "$ProjectRoot\core-api-go"
$env:GOOS = "linux"; $env:GOARCH = "amd64"; $env:CGO_ENABLED = "0"
go build -o soc-core-api-linux .
if (-not $?) { throw "core-api build failed" }
Pop-Location

Run "Build agent-go (linux/amd64)..."
Push-Location "$ProjectRoot\agent-go"
$env:GOOS = "linux"; $env:GOARCH = "amd64"; $env:CGO_ENABLED = "0"
go build -o soc-agent-linux .
if (-not $?) { throw "agent linux build failed" }
Pop-Location

if ($BuildWindows) {
    Run "Build agent-go (windows/amd64)..."
    Push-Location "$ProjectRoot\agent-go"
    $env:GOOS = "windows"; $env:GOARCH = "amd64"; $env:CGO_ENABLED = "0"
    go build -o soc-agent-windows.exe .
    if (-not $?) { throw "agent windows build failed" }
    Pop-Location

    Run "Copiando Windows agent para dist..."
    $dist = "$ProjectRoot\dist"
    New-Item -ItemType Directory -Path $dist -Force | Out-Null
    Copy-Item "$ProjectRoot\agent-go\soc-agent-windows.exe" "$dist\soc-agent-windows.exe"

    Run "Gerando install-windows-agent.ps1..."
    $installScript = @'
param(
    [Parameter(Mandatory=$true)][string[]]$Targets,
    [string]$VectorUrl = "__VECTOR_URL__",
    [string]$AgentExe = "$PSScriptRoot\soc-agent-windows.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "=== GuardianSOC Windows Agent Install ===" -ForegroundColor Cyan

foreach ($t in $Targets) {
    Write-Host "`n>>> Instalando em $t..." -ForegroundColor Yellow

    if (-not (Test-WSMan $t 2>$null)) {
        Write-Host "[ERRO] WinRM nao disponivel em $t" -ForegroundColor Red
        continue
    }

    $s = New-PSSession -ComputerName $t -ErrorAction Stop

    Invoke-Command -Session $s -ScriptBlock {
        param($vecUrl)
        New-Item -ItemType Directory -Path "C:\ProgramData\GuardianSOC" -Force | Out-Null
    } -ArgumentList $VectorUrl

    Copy-Item -Path $AgentExe -Destination "C:\ProgramData\GuardianSOC\soc-agent.exe" -ToSession $s -Force

    Invoke-Command -Session $s -ScriptBlock {
        param($vecUrl)
        $svcName = "GuardianSOCAgent"
        $svcPath = "C:\ProgramData\GuardianSOC\soc-agent.exe"

        sc.exe stop $svcName 2>$null
        sc.exe delete $svcName 2>$null
        Start-Sleep 1

        sc.exe create $svcName binPath= "$svcPath" start= auto
        sc.exe description $svcName "GuardianSOC - Windows Event Log Collector"

        [Environment]::SetEnvironmentVariable("VECTOR_URL", $vecUrl, "Machine")
        [Environment]::SetEnvironmentVariable("GUARDIANSOC_AGENT_DIR", "C:\ProgramData\GuardianSOC", "Machine")

        sc.exe start $svcName
        Start-Sleep 2
        Write-Host "[OK] Service: $(sc.exe query $svcName | Out-String)"
    } -ArgumentList $VectorUrl

    Remove-PSSession $s
    Write-Host "[OK] Agente instalado em $t" -ForegroundColor Green
}
'@
    $installScript = $installScript.Replace("__VECTOR_URL__", $VectorUrl)
    $installScript | Set-Content "$dist\install-windows-agent.ps1" -Encoding UTF8

    Write-Host "`nWindows agent pronto em: $dist\soc-agent-windows.exe" -ForegroundColor Green
    Write-Host "Para instalar em maquinas Windows:" -ForegroundColor Gray
    Write-Host "  .\dist\install-windows-agent.ps1 -Targets @('PC01','PC02')" -ForegroundColor Gray
}

# 2. Package files
Run "Package deployment files..."
$pkg = "$ProjectRoot\.tmp\deploy"
if (Test-Path $pkg) { Remove-Item -Recurse -Force $pkg }
New-Item -ItemType Directory -Path "$pkg\core-api" -Force | Out-Null
New-Item -ItemType Directory -Path "$pkg\agent" -Force | Out-Null
New-Item -ItemType Directory -Path "$pkg\detection" -Force | Out-Null
New-Item -ItemType Directory -Path "$pkg\playbooks" -Force | Out-Null
New-Item -ItemType Directory -Path "$pkg\pipeline" -Force | Out-Null
New-Item -ItemType Directory -Path "$pkg\systemd" -Force | Out-Null

# Binaries
Copy-Item "$ProjectRoot\core-api-go\soc-core-api-linux" "$pkg\core-api\core-api"
Copy-Item "$ProjectRoot\agent-go\soc-agent-linux" "$pkg\agent\soc-agent"

# Python detection (skip venv/pycache)
Copy-Item "$ProjectRoot\automation-python\detection" "$pkg\detection\" -Recurse -Exclude @("__pycache__", "*.pyc", "venv")
Copy-Item "$ProjectRoot\automation-python\correlation" "$pkg\detection\" -Recurse -Exclude @("__pycache__", "*.pyc", "venv")
Copy-Item "$ProjectRoot\automation-python\requirements.txt" "$pkg\detection\"

# Playbooks
Copy-Item "$ProjectRoot\automation-python\playbooks" "$pkg\playbooks\" -Recurse -Exclude @("__pycache__", "*.pyc", "venv")

# Vector config (YAML format)
Copy-Item "$ProjectRoot\pipeline-vector\vector.yaml" "$pkg\pipeline\vector.yaml" -ErrorAction SilentlyContinue
if (-not (Test-Path "$pkg\pipeline\vector.yaml")) {
    # Generate vector.yaml from the current config
    @"
sources:
  agent_http:
    type: http_server
    address: 0.0.0.0:8080
    encoding: json

sinks:
  console:
    type: console
    inputs: [agent_http]
    target: stdout
    encoding:
      codec: json

  core_api:
    type: http
    inputs: [agent_http]
    uri: http://localhost:8090/api/v1/events/internal
    encoding:
      codec: json
    method: post

  events_file:
    type: file
    inputs: [agent_http]
    path: /var/log/soc/events.jsonl
    encoding:
      codec: json
"@ | Set-Content "$pkg\pipeline\vector.yaml" -Encoding UTF8
}

# Systemd service files
@"
[Unit]
Description=SOC V2.0 Core API
After=network.target

[Service]
Type=simple
User=cipriano
ExecStart=/opt/soc/core-api/core-api
Restart=on-failure
RestartSec=5
Environment=PORT=8090
Environment=API_KEY=$APIKey
Environment=DB_PATH=/opt/soc/core-api/alerts.json

[Install]
WantedBy=multi-user.target
"@ | Set-Content "$pkg\systemd\soc-core-api.service" -Encoding UTF8

@"
[Unit]
Description=SOC V2.0 Log Agent
After=network.target

[Service]
Type=simple
User=cipriano
WorkingDirectory=/opt/soc/agent
ExecStart=/opt/soc/agent/soc-agent
Restart=on-failure
RestartSec=5
Environment=VECTOR_URL=http://localhost:8080

[Install]
WantedBy=multi-user.target
"@ | Set-Content "$pkg\systemd\soc-agent.service" -Encoding UTF8

@"
[Unit]
Description=SOC Detection Engine
After=vector.service soc-core-api.service
Requires=vector.service soc-core-api.service

[Service]
Type=simple
User=cipriano
Group=cipriano
WorkingDirectory=/opt/soc/detection
ExecStart=/opt/soc/detection/venv/bin/python -m detection.engine --input /var/log/soc/events.jsonl --api http://localhost:8090
Environment=PYTHONPATH=/opt/soc/detection
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"@ | Set-Content "$pkg\systemd\soc-detection.service" -Encoding UTF8

@"
[Unit]
Description=SOC Playbook Runner
After=soc-core-api.service soc-detection.service
Requires=soc-core-api.service

[Service]
Type=simple
User=cipriano
Group=cipriano
WorkingDirectory=/opt/soc/playbooks
ExecStart=/opt/soc/detection/venv/bin/python /opt/soc/playbooks/runner.py
Environment=PYTHONPATH=/opt/soc
Environment=CORE_API_URL=http://localhost:8090
Environment=API_KEY=$APIKey
Environment=BLOCK_WHITELIST=192.168.2.1,192.168.2.30,127.0.0.1
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"@ | Set-Content "$pkg\systemd\soc-playbook.service" -Encoding UTF8

# Sudoers for playbook
@"
cipriano ALL=(root) NOPASSWD: /sbin/iptables, /usr/sbin/iptables
"@ | Set-Content "$pkg\systemd\soc-playbook.sudoers" -Encoding UTF8

# Create setup script
@"
#!/bin/bash
set -e

SRC=/tmp/deploy
SLEEP=${SLEEP:-2}

echo "[SETUP] GuardianSOC - Server Setup"

# Install deps
if ! command -v go &>/dev/null; then
    echo "[SETUP] Instalando Go..."
    wget -q https://go.dev/dl/go1.26.4.linux-amd64.tar.gz -O /tmp/go.tar.gz
    tar -C /usr/local -xzf /tmp/go.tar.gz
    echo 'export PATH=/usr/local/go/bin:'\"\$PATH\" >> /etc/profile.d/go.sh
fi
export PATH=/usr/local/go/bin:\$PATH

# Python venv
if [ ! -d /opt/soc/detection/venv ]; then
    echo "[SETUP] Criando venv Python..."
    python3 -m venv /opt/soc/detection/venv
    /opt/soc/detection/venv/bin/pip install -r \$SRC/detection/requirements.txt 2>/dev/null || true
fi

# Directories
echo "[SETUP] Criando diretorios..."
mkdir -p /opt/soc/core-api /opt/soc/agent /opt/soc/detection/rules /opt/soc/detection/correlation/rules /opt/soc/playbooks /var/log/soc

# Copy binaries
echo "[SETUP] Copiando binarios..."
cp \$SRC/core-api/core-api /opt/soc/core-api/core-api
chmod +x /opt/soc/core-api/core-api
cp \$SRC/agent/soc-agent /opt/soc/agent/soc-agent
chmod +x /opt/soc/agent/soc-agent

# Copy Python modules
echo "[SETUP] Copiando modulos Python..."
cp -r \$SRC/detection/detection /opt/soc/detection/
cp -r \$SRC/detection/correlation /opt/soc/detection/
cp -r \$SRC/playbooks/playbooks /opt/soc/playbooks/

# Systemd services
echo "[SETUP] Instalando services..."
cp \$SRC/systemd/soc-core-api.service /etc/systemd/system/
cp \$SRC/systemd/soc-agent.service /etc/systemd/system/
cp \$SRC/systemd/soc-detection.service /etc/systemd/system/
cp \$SRC/systemd/soc-playbook.service /etc/systemd/system/

# Sudoers
cp \$SRC/systemd/soc-playbook.sudoers /etc/sudoers.d/soc-playbook
chmod 440 /etc/sudoers.d/soc-playbook

# Vector config
cp \$SRC/pipeline/vector.yaml /etc/vector/vector.yaml

# Reload systemd
systemctl daemon-reload

# Enable services (vector should already be installed)
systemctl enable soc-core-api soc-agent soc-detection soc-playbook 2>/dev/null || true

echo "[SETUP] OK. Para iniciar: systemctl start soc-core-api soc-agent soc-detection soc-playbook"
echo "[SETUP] OU: reboot (tudo iniciara automaticamente)"
"@ | Set-Content "$pkg\setup-server.sh" -Encoding UTF8

# 3. SCP to server
Run "SCP para $Host..."
$scpKey = $Key -replace '\\', '/'
if (Test-Path "$ProjectRoot\.ssh\config") {
    scp -F "$ProjectRoot\.ssh\config" -r "$pkg\*" "${User}@${Host}:/tmp/deploy/"
} else {
    scp -i $scpKey -r "$pkg\*" "${User}@${Host}:/tmp/deploy/"
}
if (-not $?) { throw "SCP failed" }

# 4. SSH to run setup
Run "Executando setup no servidor..."
if (Test-Path "$ProjectRoot\.ssh\config") {
    ssh -F "$ProjectRoot\.ssh\config" "${User}@${Host}" "chmod +x /tmp/deploy/setup-server.sh && sudo bash /tmp/deploy/setup-server.sh"
} else {
    ssh -i $scpKey "${User}@${Host}" "sudo bash /tmp/deploy/setup-server.sh"
}

# 5. Start services (unless Fast mode)
if (-not $Fast) {
    Run "Iniciando services..."
    if (Test-Path "$ProjectRoot\.ssh\config") {
        ssh -F "$ProjectRoot\.ssh\config" "${User}@${Host}" "sudo systemctl restart soc-core-api soc-agent soc-detection soc-playbook"
    } else {
        ssh -i $scpKey "${User}@${Host}" "sudo systemctl restart soc-core-api soc-agent soc-detection soc-playbook"
    }
    Start-Sleep 3

    Run "Verificando health..."
    if (Test-Path "$ProjectRoot\.ssh\config") {
        $health = ssh -F "$ProjectRoot\.ssh\config" "${User}@${Host}" "curl -s http://localhost:8090/api/v1/health" 2>$null
    } else {
        $health = ssh -i $scpKey "${User}@${Host}" "curl -s http://localhost:8090/api/v1/health" 2>$null
    }
    Write-Host "Health: $health" -ForegroundColor Green
}

Write-Host "`n=== Deploy completo ===" -ForegroundColor Cyan
Write-Host "Dashboard: http://${Host}:8090/" -ForegroundColor Green
