#!/usr/bin/env python3
"""Gera certificados TLS auto-assinados para o SOC.
Uso: python gen_certs.py [--dir /etc/opensearch/certs]

Gera:
  root-ca.pem   — CA self-signed (para trusted)
  admin.pem     — Certificado do servidor
  admin-key.pem — Chave privada do servidor
"""
import argparse, os, subprocess, sys

CERTS_CONF = """
[req]
distinguished_name = req_distinguished_name
x509_extensions = v3_ca
prompt = no

[req_distinguished_name]
CN = SOC V2.0 Root CA

[v3_ca]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign

[server_cert]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
subjectAltName = DNS:soc-server, DNS:localhost, IP:192.168.2.30, IP:127.0.0.1
"""

def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[ERRO] {cmd}: {r.stderr.strip()}")
        sys.exit(1)
    return r.stdout.strip()

def gen_certs(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ca_key = os.path.join(out_dir, "root-ca-key.pem")
    ca_cert = os.path.join(out_dir, "root-ca.pem")
    server_key = os.path.join(out_dir, "admin-key.pem")
    server_csr = os.path.join(out_dir, "admin.csr")
    server_cert = os.path.join(out_dir, "admin.pem")

    conf_path = os.path.join(out_dir, "openssl.conf")
    with open(conf_path, "w") as f:
        f.write(CERTS_CONF.strip())

    if os.path.exists(ca_cert):
        print(f"[OK] Certificados ja existem em {out_dir}")
        return

    print("[1/4] Gerando CA key...")
    run(f"openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out {ca_key}")

    print("[2/4] Gerando CA certificate...")
    run(f"openssl req -x509 -new -nodes -key {ca_key} -sha256 -days 3650 -config {conf_path} -out {ca_cert}")

    print("[3/4] Gerando server key + CSR...")
    run(f"openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out {server_key}")
    run(f"openssl req -new -key {server_key} -out {server_csr} -subj '/CN=soc-server' -addext 'subjectAltName=DNS:soc-server,DNS:localhost,IP:192.168.2.30,IP:127.0.0.1'")

    print("[4/4] Assinando certificado do servidor...")
    run(f"openssl x509 -req -in {server_csr} -CA {ca_cert} -CAkey {ca_key} -CAcreateserial -out {server_cert} -days 365 -sha256 -extfile {conf_path} -extensions server_cert")

    os.remove(server_csr)
    os.remove(conf_path)
    os.chmod(server_key, 0o600)
    os.chmod(ca_key, 0o600)

    print(f"\n[OK] Certificados gerados em {out_dir}")
    print(f"  CA:        {ca_cert}")
    print(f"  Servidor:  {server_cert}")
    print(f"  Chave:     {server_key}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dir", default="/etc/opensearch/certs")
    args = p.parse_args()
    gen_certs(args.dir)
