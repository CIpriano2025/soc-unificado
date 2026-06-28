#!/usr/bin/env bash
set -euo pipefail

# SOC V2.0 — Web UI Standalone Installer (Linux)
# Usage: ./install-webui.sh [--api URL] [--key KEY] [--port PORT] [--dir DIR]

API_URL="${API_URL:-http://localhost:8090}"
API_KEY="${SOC_API_KEY:-}"
PORT="${PORT:-8080}"
INSTALL_DIR="${INSTALL_DIR:-/opt/soc/webui}"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --api) API_URL="$2"; shift 2 ;;
        --key) API_KEY="$2"; shift 2 ;;
        --port) PORT="$2"; shift 2 ;;
        --dir) INSTALL_DIR="$2"; shift 2 ;;
        --help) echo "Usage: $0 [--api URL] [--key KEY] [--port PORT] [--dir DIR]"; exit 0 ;;
        *) echo "Unknown: $1"; exit 1 ;;
    esac
done

echo "=== SOC V2.0 — Instalador Web UI Standalone ==="
echo ""

ARCH=$(uname -m)
case "$ARCH" in
    x86_64) ARCH="amd64" ;;
    aarch64|arm64) ARCH="arm64" ;;
    *) echo "Arch not supported: $ARCH"; exit 1 ;;
esac
echo "Platform: Linux $ARCH"

# Create directories
mkdir -p "$INSTALL_DIR/data"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="$SCRIPT_DIR/../webui-server"
BIN_PATH="$INSTALL_DIR/soc-webui"

echo "Building from: $SRC_DIR"
pushd "$SRC_DIR" > /dev/null
GOOS=linux GOARCH="$ARCH" CGO_ENABLED=0 go build -ldflags="-s -w" -o "$BIN_PATH" .
popd > /dev/null
echo "Binary: $BIN_PATH"

# Create config
cat > "$INSTALL_DIR/config.env" <<EOF
SOC_API_URL=$API_URL
SOC_API_KEY=$API_KEY
PORT=$PORT
EOF
echo "Config: $INSTALL_DIR/config.env"

# Create systemd service
SERVICE_NAME="soc-webui"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
if [ -d "/etc/systemd/system" ]; then
    sudo tee "$SERVICE_FILE" > /dev/null <<EOF
[Unit]
Description=SOC V2.0 Web UI Standalone
After=network.target

[Service]
Type=simple
EnvironmentFile=$INSTALL_DIR/config.env
ExecStart=$BIN_PATH --api $API_URL --port $PORT
WorkingDirectory=$INSTALL_DIR/data
Restart=on-failure
RestartSec=5
User=nobody
Group=nogroup

[Install]
WantedBy=multi-user.target
EOF
    sudo systemctl daemon-reload
    sudo systemctl enable "$SERVICE_NAME" 2>/dev/null || true
    echo "Service created: $SERVICE_NAME"
    echo "Start with: sudo systemctl start $SERVICE_NAME"
fi

echo ""
echo "Installation complete!"
echo "To start: $BIN_PATH --api $API_URL --port $PORT"
echo "Or via systemd: sudo systemctl start $SERVICE_NAME"
echo ""
echo "Open: http://localhost:$PORT"
