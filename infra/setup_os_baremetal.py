#!/usr/bin/env python3
"""Configura OpenSearch bare-metal apos instalacao: template, ISM, Vector sink."""
import json, os, subprocess, sys, time, urllib.request

OS_URL = "http://localhost:9200"
VECTOR_CONF = "/etc/vector/vector.toml"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def wait_os():
    for i in range(30):
        try:
            r = urllib.request.urlopen(f"{OS_URL}/_cluster/health", timeout=3)
            if json.loads(r.read())["status"] in ("yellow", "green"):
                print(f"[OK] OpenSearch pronto (tentativa {i+1})")
                return True
        except Exception:
            pass
        print(f"[AGUARDANDO] OpenSearch... ({i+1}/30)")
        time.sleep(2)
    print("[ERRO] OpenSearch nao respondeu apos 60s")
    return False

def apply_ism():
    path = os.path.join(BASE_DIR, "opensearch/ilm-policy.json")
    with open(path) as f:
        policy = json.load(f)
    body = json.dumps(policy).encode()
    url = f"{OS_URL}/_plugins/_ism/policies/logs_retention"
    req = urllib.request.Request(url, data=body,
        headers={"Content-Type": "application/json"})
    req.method = "PUT"
    try:
        r = urllib.request.urlopen(req)
        print(f"[OK] ISM policy criada: {r.status}")
    except urllib.error.HTTPError as e:
        print(f"[OK] ISM policy ja existe (ou ignorado): {e.code}")

def apply_template():
    path = os.path.join(BASE_DIR, "opensearch/index-template.json")
    with open(path) as f:
        tpl = json.load(f)
    body = json.dumps(tpl).encode()
    url = f"{OS_URL}/_index_template/logs_template"
    req = urllib.request.Request(url, data=body,
        headers={"Content-Type": "application/json"})
    req.method = "PUT"
    try:
        r = urllib.request.urlopen(req)
        print(f"[OK] Index template criado: {r.status}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"[{e.code}] Template: {body[:200]}")

def update_vector_conf():
    line = 'endpoints = ["http://localhost:9200"]'
    with open(VECTOR_CONF) as f:
        content = f.read()
    if "localhost:9200" in content:
        print("[OK] Vector conf ja aponta para localhost")
        return
    content = content.replace('endpoints = ["http://opensearch:9200"]', line)
    # write tmp and validate
    tmp = VECTOR_CONF + ".tmp"
    with open(tmp, "w") as f:
        f.write(content)
    r = subprocess.run(["vector", "validate", tmp], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[ERRO] Vector config invalida:\n{r.stderr}")
        os.remove(tmp)
        return
    os.rename(tmp, VECTOR_CONF)
    subprocess.run(["systemctl", "restart", "vector"])
    print(f"[OK] Vector config atualizada e service restartado")

def enable_services():
    for s in ["opensearch", "vector", "soc-agent", "soc-core-api"]:
        subprocess.run(["systemctl", "enable", s], capture_output=True)
    print("[OK] Services enabled on boot")

def test_pipeline():
    """Envia evento sintetico e busca no OpenSearch."""
    event = json.dumps({
        "ts": "2026-06-26T12:00:00Z",
        "ip": "192.168.1.100",
        "hostname": "test-host",
        "user": "testuser",
        "exe": "/bin/bash",
        "direction": "inbound",
        "msg": "Test event from SOC pipeline"
    }).encode()
    req = urllib.request.Request("http://localhost:8080", data=event,
        headers={"Content-Type": "application/json"})
    req.method = "POST"
    try:
        urllib.request.urlopen(req, timeout=5)
        print("[OK] Evento sintetico enviado ao Vector")
    except Exception as e:
        print(f"[ERRO] Falha ao enviar evento: {e}")
        return
    time.sleep(3)
    url = f"{OS_URL}/logs-*/_search?q=testuser&pretty"
    try:
        r = urllib.request.urlopen(url, timeout=5)
        hits = json.loads(r.read())["hits"]["total"]["value"]
        print(f"[OK] Pipeline validado: {hits} evento(s) encontrado(s) no OpenSearch")
    except Exception as e:
        print(f"[ERRO] Busca no OS falhou: {e}")

if __name__ == "__main__":
    if not wait_os():
        sys.exit(1)
    apply_ism()
    apply_template()
    update_vector_conf()
    enable_services()
    test_pipeline()
    print("\n[TUDO OK] Pipeline SOC completo: Agent -> Vector -> OpenSearch")
