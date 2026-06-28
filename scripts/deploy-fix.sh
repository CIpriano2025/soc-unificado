#!/bin/bash
# SOC V2.0 — Deploy Fix: agent + memory limit + cleanup
# Uso: ./deploy-fix.sh
set -euo pipefail

echo "=== 1. Atualizando systemd unit com MemoryMax ==="
sudo tee /etc/systemd/system/soc-agent.service > /dev/null << 'UNIT'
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
MemoryMax=200M
MemoryHigh=150M
Environment=VECTOR_URL=http://localhost:8080
Environment=CORE_API_URL=http://localhost:8090

[Install]
WantedBy=multi-user.target
UNIT

echo "=== 2. Reload systemd ==="
sudo systemctl daemon-reload

echo "=== 3. Backup do binário antigo ==="
if [ -f /opt/soc/agent/soc-agent ]; then
    cp /opt/soc/agent/soc-agent /opt/soc/agent/soc-agent.bak.$(date +%s)
    rm -f /opt/soc/agent/soc-agent.bak
fi

echo "=== 4. Verificar binário novo ==="
ls -lh /opt/soc/agent/soc-agent
file /opt/soc/agent/soc-agent

echo "=== 5. Limpar buffer antigo ==="
rm -f /opt/soc/agent/agent-buffer.jsonl

echo "=== 6. Habilitar e iniciar agente ==="
sudo systemctl enable soc-agent
sudo systemctl start soc-agent
sleep 2
sudo systemctl status soc-agent --no-pager | head -10

echo "=== 7. Verificar RAM ==="
free -h

echo "=== 8. Pipeline test ==="
curl -s http://localhost:8090/api/v1/health | python -m json.tool 2>/dev/null || echo "API healthcheck indisponivel"

echo ""
echo "=== DEPLOY CONCLUIDO ==="
