param(
    [string]$ApiUrl = "http://localhost:8090",
    [string]$ApiKey = "",
    [string]$Port = "8080",
    [string]$InstallDir = "$env:LOCALAPPDATA\soc-webui",
    [switch]$Help
)

if ($Help) {
    Write-Host @"
Instalador do Web UI Standalone — SOC V2.0
Uso: .\install-webui.ps1 [-ApiUrl URL] [-ApiKey KEY] [-Port PORT] [-InstallDir DIR]
  -ApiUrl     URL da Core API (default: http://localhost:8090)
  -ApiKey     Chave de API (default: usa env SOC_API_KEY)
  -Port       Porta do servidor web (default: 8080)
  -InstallDir Diretorio de instalacao (default: ~\AppData\Local\soc-webui)
"@
    exit 0
}

Write-Host "=== SOC V2.0 — Instalador Web UI Standalone ===" -ForegroundColor Cyan
Write-Host ""

# Resolve paths
$BinName = "soc-webui.exe"
$BinPath = Join-Path $InstallDir $BinName
$DataDir = Join-Path $InstallDir "data"

# Create directories
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
New-Item -ItemType Directory -Path $DataDir -Force | Out-Null

# Detect architecture
$arch = if ([Environment]::Is64BitOperatingSystem) { "amd64" } else { "386" }
Write-Host "Plataforma: Windows $arch"

# Build from source (assumes Go installed)
$SrcDir = Join-Path $PSScriptRoot "..\webui-server"
Write-Host "Compilando de: $SrcDir"
Push-Location $SrcDir
$env:GOOS = "windows"
$env:GOARCH = $arch
$env:CGO_ENABLED = "0"
go build -o $BinPath -ldags="-s -w" . 2>&1 | Out-Null
if (-not $?) {
    Write-Host "ERRO: falha ao compilar webui-server" -ForegroundColor Red
    Pop-Location
    exit 1
}
Pop-Location
Write-Host "Binario compilado: $BinPath" -ForegroundColor Green

# Create config
if (-not $ApiKey) { $ApiKey = $env:SOC_API_KEY }
$ConfigPath = Join-Path $InstallDir "config.env"
@"
SOC_API_URL=$ApiUrl
SOC_API_KEY=$ApiKey
PORT=$Port
"@ | Set-Content -Path $ConfigPath
Write-Host "Config criada: $ConfigPath" -ForegroundColor Green

# Create shortcut on desktop
$WScriptShell = New-Object -ComObject WScript.Shell
$ShortcutPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "SOC Web UI.lnk"
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "cmd.exe"
$Shortcut.Arguments = "/c `"$BinPath --api $ApiUrl --port $Port`""
$Shortcut.Description = "SOC V2.0 — Web UI Standalone"
$Shortcut.WorkingDirectory = $DataDir
$Shortcut.Save()
Write-Host "Atalho criado na Area de Trabalho" -ForegroundColor Green

# Register firewall rule (optional)
try {
    netsh advfirewall firewall add rule name="SOC Web UI" dir=in action=allow program="$BinPath" enable=yes 2>&1 | Out-Null
    Write-Host "Regra de firewall criada" -ForegroundColor Green
} catch {
    Write-Host "Aviso: nao foi possivel criar regra de firewall (execute como admin)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Instalacao concluida!" -ForegroundColor Green
Write-Host "Para iniciar: $BinPath --api $ApiUrl --port $Port"
Write-Host "Ou clique no atalho 'SOC Web UI' na Area de Trabalho"
Write-Host ""
Write-Host "Para configurar como servico Windows:"
Write-Host "  sc create soc-webui binPath=`"$BinPath --api $ApiUrl --port $Port`" start=auto"
