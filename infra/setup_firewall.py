#!/usr/bin/env python3
"""Aplica regras UFW para isolar servicos SOC no host unico.
Uso: python setup_firewall.py [--apply]
     (sem --apply: mostra o plano)
"""
import os, sys

RULES = [
    ("22/tcp",    "SSH"),
    ("8090/tcp",  "Core API SOC"),
]

LOCAL_ONLY = [
    ("8080/tcp",  "Vector pipeline"),
    ("9200/tcp",  "OpenSearch"),
    ("6379/tcp",  "Redis"),
]

def plan():
    print("=== PLANO UFW para SOC V2.0 ===\n")
    print("Politica padrao: DENY incoming, ALLOW outgoing\n")
    print("Portas liberadas (qualquer origem):")
    for port, desc in RULES:
        print(f"  {port:12s} — {desc}")
    print("\nPortas restritas a localhost:")
    for port, desc in LOCAL_ONLY:
        print(f"  {port:12s} — {desc}")
    print(f"\nComando para aplicar: {sys.argv[0]} --apply")

def apply():
    cmds = []
    cmds.append("ufw --force reset")
    cmds.append("ufw default deny incoming")
    cmds.append("ufw default allow outgoing")
    for port, desc in RULES:
        cmds.append(f"ufw allow {port} comment '{desc}'")
    for port, desc in LOCAL_ONLY:
        cmds.append(f"ufw allow from 127.0.0.1 to any port {port} proto {port.split('/')[0]} comment '{desc}'")
    cmds.append("ufw --force enable")
    cmds.append("ufw status verbose")
    for cmd in cmds:
        print(f"$ {cmd}")
        rc = os.system(cmd)
        if rc != 0:
            print(f"[ERRO] Comando falhou (exit {rc}): {cmd}", file=sys.stderr)

if __name__ == "__main__":
    if "--apply" in sys.argv:
        apply()
    else:
        plan()
