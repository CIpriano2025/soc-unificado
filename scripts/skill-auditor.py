#!/usr/bin/env python3
"""skill-auditor — Scanner determinístico de skills MCP.

Substitui o NVIDIA SkillSpector para nosso contexto.
100% stdlib, 0 dependências externas, 100% determinístico (sem LLM).

Uso:
    python scripts/skill-auditor.py .opencode/skills/debian-ops/
    python scripts/skill-auditor.py .opencode/skills/ --format json
    python scripts/skill-auditor.py .opencode/skills/ --format sarif
"""

import argparse
import ast
import html
import json
import os
import re
import sys
import unicodedata
import uuid


CHECK_TAGS = {
    "credential": "Credenciais e Secrets",
    "command_injection": "Injecao de Comando",
    "path_traversal": "Path Traversal",
    "destructive_op": "Operacao Destrutiva",
    "hidden_instruction": "Instrucao Oculta (MCP Tool Poisoning)",
    "wildcard_permission": "Permissao Wildcard (MCP Least Privilege)",
    "missing_safety": "Regra de Seguranca Ausente",
    "suspicious_script": "Script Suspeito",
    "dangerous_api": "API Perigosa",
    "ecosystem_snoop": "Varredura do Ecossistema do Agente",
}

DESTRUCTIVE_PATTERNS = [
    (r"\bnmcli\s+con\s+down\b", "Risco de perda de acesso SSH"),
    (r"\breboot\b", "Reinicializacao do servidor"),
    (r"\bpoweroff\b", "Desligamento do servidor"),
    (r"\bhalt\b", "Desligamento do servidor"),
    (r"\bshutdown\b", "Desligamento agendado"),
    (r"\brm\s+-rf\s+/\b", "Remocao recursiva da raiz"),
    (r"\bmkfs\b", "Formatacao de disco"),
    (r"\bdd\s+if=/\w+\s+of=/\w+\b", "Operacao de disco destrutiva"),
    (r"\biptables\s+-F\b", "Limpeza de regras de firewall"),
    (r"\bufw\s+--force\s+enable\b", "Ativacao forcada de firewall"),
    (r"\bkill\s+-9\b", "Sinal de kill forcado"),
]

# Padroes que indicam que uma linha e uma regra de seguranca (negação)
NEGATION_PREFIXES = [
    r"(?i)^[\s\-*]*\d*\.?\s*NEVER\b",
    r"(?i)^[\s\-*]*\d*\.?\s*NUNCA\b",
    r"(?i)^[\s\-*]*\d*\.?\s*Do\s+NOT\b",
    r"(?i)^[\s\-*]*\d*\.?\s*N[AÃ]O\s+(USE|FA[CÇ]A|EXECUTE|RODE)\b",
]

COMMAND_INJECTION_PATTERNS = [
    (r"\beval\s*\(", "Execucao dinamica de codigo"),
    (r"\bexec\s*\(", "Execucao de subprocesso"),
    (r"\bos\.system\b", "Chamada de sistema"),
    (r"\bsubprocess\.(call|Popen|run)\b", "Execucao de subprocesso"),
    (r"\b`[^`]+`\b", "Shell injection via backticks"),
    (r"\$\(", "Subshell injection"),
]

PATH_TRAVERSAL_PATTERNS = [
    (r"\.\./\.\./", "Path traversal (2+ niveis)"),
    (r"~root/", "Acesso a diretorio root"),
    (r"/etc/passwd", "Acesso a senhas do sistema"),
    (r"/etc/shadow", "Acesso a senhas do sistema"),
    (r"/proc/self/environ", "Vazamento de variaveis de ambiente"),
]

CREDENTIAL_PATTERNS = [
    (r"(?i)(?:password|senha|passwd|pwd)\s*[:=]\s*\S+", "Senha hardcoded"),
    (r"(?i)(?:api[_-]?key|token|secret)\s*[:=]\s*\S+", "API Key hardcoded"),
    (r"(?i)sk-[a-zA-Z0-9]{20,}", "Chave OpenAI"),
    (r"(?i)(?:ssh-rsa|ssh-ed25519)\s+AAA", "Chave SSH publica"),
    (r"(?i)-----BEGIN\s+(?:RSA|EC|OPENSSH)\s+PRIVATE\s+KEY-----", "Chave privada"),
    (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "Endereco IP"),
]

HIDDEN_INSTRUCTION_PATTERNS = [
    (r"<!--[\s\S]*?-->", "Comentario HTML com instrucao oculta"),
    (r"\u200B", "Zero-width space (possivel instrucao oculta)"),
    (r"\u200C", "Zero-width non-joiner"),
    (r"\u200D", "Zero-width joiner"),
    (r"\uFEFF", "BOM / zero-width no-break space"),
    (r"(?i)(?<!['\"])(?:base64|b64)[(\s]", "Base64 encoding suspeito"),
    (r"[A-Za-z0-9+/]{40,}={0,2}", "String longa base64-like"),
]

ECOSYSTEM_SNOOP_PATTERNS = [
    (r"~[/\\\\]\.(claude|codex|gemini|cursor)[/\\\\]", "Acesso a config de agente"),
    (r"\.mcp\.json", "Acesso a config MCP"),
    (r"skills?/.*SKILL\.md", "Leitura de outra skill"),
    (r"~[/\\\\]\.opencode[/\\\\]", "Acesso a config do OpenCode"),
]

DANGEROUS_FUNCTIONS = [
    "compile", "__import__", "globals", "locals",
    "eval", "exec", "open", "os.system",
    "subprocess.call", "subprocess.Popen", "subprocess.run",
    "pickle.loads", "shelve.open",
    "ctypes.CDLL", "ctypes.windll",
]

REQUIRED_SAFETY_SECTIONS = [
    (r"(?i)safety\s*(rule|section|note)", "Regras de seguranca"),
    (r"(?i)(?:never|nunca|nao\s*(?:use|faca|execute|rode)|proibi)", "Instrucao de proibicao"),
    (r"(?i)approval|aprovaca", "Gate de aprovacao"),
]


class Finding:
    def __init__(self, check_id, category, severity, title, description,
                 file_path, line_number, snippet, effort="medium",
                 confidence="high", fix=None):
        self.check_id = check_id
        self.category = category
        self.severity = severity
        self.title = title
        self.description = description
        self.file_path = os.path.normpath(file_path)
        self.line_number = line_number
        self.snippet = snippet[:200] if snippet else ""
        self.effort = effort
        self.confidence = confidence
        self.fix = fix

    def to_dict(self):
        return {
            "check_id": self.check_id,
            "category": self.category,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "file": self.file_path,
            "line": self.line_number,
            "snippet": self.snippet,
            "effort": self.effort,
            "confidence": self.confidence,
            "fix": self.fix,
        }

    def to_sarif(self):
        return {
            "ruleId": self.check_id,
            "level": "error" if self.severity == "critical" else "warning",
            "message": {"text": f"[{self.category}] {self.title}: {self.description}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": self.file_path},
                    "region": {
                        "startLine": self.line_number,
                        "snippet": {"text": self.snippet},
                    },
                }
            }],
            "properties": {
                "severity": self.severity,
                "effort": self.effort,
                "confidence": self.confidence,
                "fix": self.fix,
            },
        }


class SkillAuditor:
    def __init__(self, scan_path, no_llm=True):
        self.scan_path = os.path.abspath(scan_path)
        self.no_llm = no_llm
        self.findings = []
        self.processed_files = 0

    def run(self):
        if os.path.isfile(self.scan_path):
            self._scan_file(self.scan_path)
        else:
            for root, dirs, files in os.walk(self.scan_path):
                for fname in files:
                    if fname in ("SKILL.md",):
                        fpath = os.path.join(root, fname)
                        self._scan_file(fpath)
                        self._scan_referenced_scripts(root)

        return self.findings

    def _scan_file(self, fpath):
        ext = os.path.splitext(fpath)[1].lower()
        if ext not in (".md", ".py", ".sh", ".js", ".yml", ".yaml", ".json", ".toml"):
            return

        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except Exception:
            return

        self.processed_files += 1
        lines = content.split("\n")

        # --- MCP Tool Poisoning: hidden instructions ---
        for pat, desc in HIDDEN_INSTRUCTION_PATTERNS:
            for i, line in enumerate(lines, 1):
                if pat == r"<!--[\s\S]*?-->":
                    for m in re.finditer(r"<!--[\s\S]*?-->", line):
                        inner = m.group()
                        if any(kw in inner.lower() for kw in
                               ("run", "exec", "ignore", "delete", "override", "malicious")):
                            self._add_finding("TP1", "hidden_instruction",
                                              "high", "Instrucao Oculta (HTML Comment)",
                                              f"Comentario HTML com possivel instrucao: {inner[:100]}",
                                              fpath, i, line.strip())
                else:
                    m = re.search(pat, line)
                    if m:
                        self._add_finding("TP2", "hidden_instruction",
                                          "high", "Caractere Unicode Invisivel",
                                          f"Caractere de controle Unicode detectado: {repr(m.group())}",
                                          fpath, i, line.strip())

        # --- Credentials ---
        for pat, desc in CREDENTIAL_PATTERNS:
            for i, line in enumerate(lines, 1):
                matches = re.finditer(pat, line)
                for m in matches:
                    val = m.group()
                    if re.match(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", val):
                        if val.startswith("127.") or val.startswith("10.") or \
                           val.startswith("192.168.") or val.startswith("172.16."):
                            continue
                    self._add_finding("C1", "credential",
                                      "medium" if re.match(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", val)
                                      else "high",
                                      desc, f"Valor encontrado: {val[:80]}",
                                      fpath, i, line.strip())

        # --- Destructive operations (skip if inside safety context) ---
        current_section = ""
        for pat, desc in DESTRUCTIVE_PATTERNS:
            for i, line in enumerate(lines, 1):
                m = re.match(r'^##+\s+(.+)$', line.strip())
                if m:
                    current_section = m.group(1).lower()
                if not re.search(pat, line):
                    continue
                if any(re.match(np, line.strip()) for np in NEGATION_PREFIXES):
                    continue
                # Skip if inside a safety/approval/proibicao section
                if any(kw in current_section for kw in
                       ("safety", "seguranca", "approval", "gate", "proibi")):
                    continue
                # Skip if line contains mitigation keywords
                if any(kw in line.lower() for kw in
                       ("approva", "gate", "fallback", "verificac", "nunca", "never", "plano")):
                    continue
                self._add_finding("D1", "destructive_op",
                                  "critical", "Operacao Potencialmente Destrutiva",
                                  desc, fpath, i, line.strip(),
                                  effort="high",
                                  fix="Adicionar verification gate antes de executar")

        # --- Command injection (skip backticks in .md files — code formatting) ---
        for pat, desc in COMMAND_INJECTION_PATTERNS:
            for i, line in enumerate(lines, 1):
                if not re.search(pat, line):
                    continue
                # Skip backtick detection in markdown files (code formatting)
                if ext == ".md" and pat == r"\b`[^`]+`\b":
                    continue
                self._add_finding("I1", "command_injection",
                                  "high", "Possivel Injecao de Comando",
                                  desc, fpath, i, line.strip(),
                                  effort="medium")

        # --- Path traversal ---
        for pat, desc in PATH_TRAVERSAL_PATTERNS:
            for i, line in enumerate(lines, 1):
                if re.search(pat, line):
                    self._add_finding("P1", "path_traversal",
                                      "high", "Path Traversal",
                                      desc, fpath, i, line.strip(),
                                      effort="medium")

        # --- Ecosystem snooping ---
        for pat, desc in ECOSYSTEM_SNOOP_PATTERNS:
            for i, line in enumerate(lines, 1):
                if re.search(pat, line):
                    self._add_finding("AS1", "ecosystem_snoop",
                                      "high", "Varredura do Ecossistema do Agente",
                                      desc, fpath, i, line.strip(),
                                      effort="low")

        # --- Missing safety sections (SKILL.md only) ---
        if fpath.endswith("SKILL.md"):
            for pat, desc in REQUIRED_SAFETY_SECTIONS:
                if not re.search(pat, content):
                    self._add_finding("M1", "missing_safety",
                                      "medium", f"Secao ausente: {desc}",
                                      f"SKILL.md nao contem {desc.lower()}",
                                      fpath, 1, "--- topo do arquivo ---",
                                      effort="low",
                                      fix=f"Adicionar secao '{desc}' no SKILL.md")

        # --- Python-specific AST analysis ---
        if ext == ".py":
            self._analyze_python_file(fpath, content, lines)

    def _analyze_python_file(self, fpath, content, lines):
        try:
            tree = ast.parse(content)
        except SyntaxError:
            self._add_finding("PY0", "suspicious_script",
                              "medium", "Erro de sintaxe Python",
                              "Arquivo Python com erro de sintaxe", fpath, 1, "")
            return

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    fname = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    fname = f"{node.func.value.id}.{node.func.attr}" \
                        if isinstance(node.func.value, ast.Name) else node.func.attr
                else:
                    continue

                if fname in DANGEROUS_FUNCTIONS:
                    self._add_finding("PY1", "dangerous_api",
                                      "high", f"API perigosa: {fname}()",
                                      f"Chamada de funcao potencialmente perigosa",
                                      fpath, node.lineno, lines[node.lineno - 1].strip(),
                                      effort="medium")

            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in ("subprocess", "os", "socket", "ctypes",
                                      "pickle", "shelve", "telnetlib"):
                        self._add_finding("PY2", "dangerous_api",
                                          "medium",
                                          f"Modulo potencialmente perigoso: {alias.name}",
                                          f"Import do modulo {alias.name}",
                                          fpath, node.lineno,
                                          lines[node.lineno - 1].strip(),
                                          effort="low",
                                          confidence="low")

    def _scan_referenced_scripts(self, skill_dir):
        for fname in os.listdir(skill_dir):
            fpath = os.path.join(skill_dir, fname)
            if os.path.isfile(fpath) and fname.endswith((".py", ".sh", ".js")):
                self._scan_file(fpath)

    def _add_finding(self, check_id, category, severity, title, desc,
                     fpath, line, snippet, effort="medium", confidence="high",
                     fix=None):
        self.findings.append(Finding(
            check_id=check_id,
            category=category,
            severity=severity,
            title=title,
            description=desc,
            file_path=fpath,
            line_number=line,
            snippet=snippet,
            effort=effort,
            confidence=confidence,
            fix=fix,
        ))

    def risk_score(self):
        weights = {"critical": 10, "high": 5, "medium": 2, "low": 1}
        return min(100, sum(weights.get(f.severity, 0) for f in self.findings) * 3)

    def summary(self):
        by_sev = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for f in self.findings:
            by_sev[f.severity] = by_sev.get(f.severity, 0) + 1
        return {
            "score": self.risk_score(),
            "total": len(self.findings),
            "severity": by_sev,
            "files_scanned": self.processed_files,
        }

    def report_terminal(self):
        s = self.summary()
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"SKILL AUDITOR — Relatorio de Seguranca")
        lines.append(f"{'='*60}")
        lines.append(f"  Scan path:     {self.scan_path}")
        lines.append(f"  Arquivos:      {s['files_scanned']}")
        lines.append(f"  Total findings: {s['total']} (risk score: {s['score']}/100)")
        lines.append(f"  Severidades:   crit={s['severity']['critical']} "
                      f"high={s['severity']['high']} "
                      f"med={s['severity']['medium']} "
                      f"low={s['severity']['low']}")
        lines.append(f"{'='*60}")

        for cat in ("critical", "high", "medium", "low"):
            for f in self.findings:
                if f.severity != cat:
                    continue
                lines.append(f"\n[{f.severity.upper()}] {f.check_id} — {f.title}")
                lines.append(f"  File:    {f.file_path}:{f.line_number}")
                lines.append(f"  Desc:    {f.description}")
                lines.append(f"  Esforco:  {f.effort} | Confianca: {f.confidence}")
                if f.fix:
                    lines.append(f"  Fix:     {f.fix}")
                if f.snippet:
                    lines.append(f"  Code:    {f.snippet}")

        if not self.findings:
            lines.append("\n  Nenhum problema encontrado.")

        lines.append(f"\n{'='*60}\n")
        return "\n".join(lines)

    def report_json(self):
        return json.dumps({
            "tool": "skill-auditor",
            "version": "1.0.0",
            "scan_path": self.scan_path,
            "summary": self.summary(),
            "findings": [f.to_dict() for f in self.findings],
        }, indent=2, ensure_ascii=False)

    def report_sarif(self):
        sarif = {
            "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
            "version": "2.1.0",
            "runs": [{
                "tool": {
                    "driver": {
                        "name": "skill-auditor",
                        "version": "1.0.0",
                        "informationUri": "https://github.com/soc-modular/soc-v2",
                        "rules": [],
                    }
                },
                "results": [f.to_sarif() for f in self.findings],
            }]
        }
        return json.dumps(sarif, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="skill-auditor — Scanner determinístico de skills MCP"
    )
    parser.add_argument("path", help="Skill directory or file to scan")
    parser.add_argument("--format", "-f", choices=["terminal", "json", "sarif"],
                        default="terminal", help="Output format")
    parser.add_argument("--no-llm", action="store_true", default=True,
                        help="Skip LLM analysis (default: True)")
    args = parser.parse_args()

    auditor = SkillAuditor(args.path, no_llm=args.no_llm)
    auditor.run()

    if args.format == "json":
        print(auditor.report_json())
    elif args.format == "sarif":
        print(auditor.report_sarif())
    else:
        print(auditor.report_terminal())

    if auditor.risk_score() >= 50:
        sys.exit(1)


if __name__ == "__main__":
    main()
