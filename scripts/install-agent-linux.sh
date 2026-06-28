#!/usr/bin/env bash
# Instala o GuardianSOC Agent em Linux (headless, terminal-only)
# Uso: sudo ./install-agent-linux.sh --server http://soc-server:8090 [--key SOC_API_KEY]

set -euo pipefail

SERVER_URL=""
API_KEY=""
INSTALL_DIR="/opt/soc/agent"
AGENT_BIN="soc-agent-linux"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --server) SERVER_URL="$2"; shift 2 ;;
        --key) API_KEY="$2"; shift 2 ;;
        --dir) INSTALL_DIR="$2"; shift 2 ;;
        --help)
            echo "Uso: $0 --server URL [--key KEY] [--dir DIR]"
            echo "  --server  URL do servidor Core API (obrigatorio)"
            echo "  --key     Chave de API (opcional — auto-registro se vazio)"
            echo "  --dir     Diretorio de instalacao (default: /opt/soc/agent)"
            exit 0 ;;
        *) echo "Desconhecido: $1"; exit 1 ;;
    esac
done

if [[ -z "$SERVER_URL" ]]; then
    echo "ERRO: --server é obrigatorio. Use: $0 --server http://soc-server:8090"
    exit 1
fi

echo "=== GuardianSOC Linux Agent Install (headless) ==="
echo "Server:  $SERVER_URL"
echo "Install: $INSTALL_DIR"
echo ""

# Create directories
mkdir -p "$INSTALL_DIR/data"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR/../agent-go"

# Detect arch
ARCH=$(uname -m)
case "$ARCH" in
    x86_64) ARCH="amd64" ;;
    aarch64|arm64) ARCH="arm64" ;;
    *) echo "Arch not supported: $ARCH"; exit 1 ;;
esac

# Build agent
echo ">>> Compilando agente para linux/$ARCH ..."
pushd "$SRC_DIR" > /dev/null
GOOS=linux GOARCH="$ARCH" CGO_ENABLED=0 go build -ldflags="-s -w" -o "$INSTALL_DIR/$AGENT_BIN" .
popd > /dev/null
echo "[OK] Binario: $INSTALL_DIR/$AGENT_BIN"

# Write config env
cat > "$INSTALL_DIR/agent.conf" <<EOF
CORE_API_URL=$SERVER_URL
EOF
if [[ -n "$API_KEY" ]]; then
    echo "SOC_API_KEY=$API_KEY" >> "$INSTALL_DIR/agent.conf"
fi
chmod 600 "$INSTALL_DIR/agent.conf"
echo "[OK] Config: $INSTALL_DIR/agent.conf"

# Create systemd service
SERVICE_NAME="soc-agent"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=GuardianSOC Agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
EnvironmentFile=$INSTALL_DIR/agent.conf
ExecStart=$INSTALL_DIR/$AGENT_BIN --server $SERVER_URL
WorkingDirectory=$INSTALL_DIR/data
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal
# Hardening
NoNewPrivileges=true
ProtectSystem=full
ProtectHome=true

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME" 2>/dev/null || true

echo ""
echo "=== Instalacao concluida ==="
echo "Iniciar: sudo systemctl start $SERVICE_NAME"
echo "Parar:   sudo systemctl stop $SERVICE_NAME"
echo "Logs:    sudo journalctl -u $SERVICE_NAME -f"
echo ""
echo "O agente ira se registrar no servidor e aguardar aprovacao."
echo "Aprove no painel SOC Web ou via API:"
echo "  PUT $SERVER_URL/api/v1/agents/<agent_id>/approve"
