#!/usr/bin/env python3
"""audit-report — Relatório consolidado de qualidade de código.

Executa linters configurados, parseia saídas e gera relatório com:
- Risco de quebrar outras partes
- Esforço estimado para correção
- Grau de confiança da solução
- Sugestão de correção

Uso:
    python scripts/audit-report.py
    python scripts/audit-report.py --format json
    python scripts/audit-report.py --module agent-go
"""

import argparse
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EFFORT_MAP = {
    "critical": "high",
    "error": "medium",
    "warning": "low",
    "info": "low",
}

RISK_MAP = {
    "critical": "high",
    "error": "medium",
    "warning": "low",
    "info": "low",
}


def run_cmd(cmd, cwd, timeout=60):
    try:
        r = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout
        )
        return r.stdout + r.stderr, r.returncode
    except Exception as e:
        return str(e), -1


def parse_go_vet(text):
    findings = []
    for line in text.split("\n"):
        m = re.match(r'^(.+?):(\d+):\d+:\s*(.+)$', line)
        if m:
            fpath, lineno, msg = m.groups()
            findings.append({
                "tool": "go vet",
                "file": os.path.normpath(fpath),
                "line": int(lineno),
                "message": msg.strip(),
                "severity": "warning",
                "effort": EFFORT_MAP.get("warning", "low"),
                "risk": RISK_MAP.get("warning", "low"),
                "confidence": "high",
                "fix": None,
            })
    return findings


def parse_golangci_lint(text):
    findings = []
    for line in text.split("\n"):
        m = re.match(r'^(.+?):(\d+):(\d+):\s*(.+?)\s+(.*)$', line)
        if m:
            fpath, lineno, col, sev, msg = m.groups()
            findings.append({
                "tool": "golangci-lint",
                "file": os.path.normpath(fpath),
                "line": int(lineno),
                "message": f"{sev}: {msg.strip()}",
                "severity": sev.strip().lower(),
                "effort": EFFORT_MAP.get(sev.strip().lower(), "medium"),
                "risk": RISK_MAP.get(sev.strip().lower(), "medium"),
                "confidence": "high",
                "fix": None,
            })
    return findings


def parse_ruff(text):
    findings = []
    for line in text.split("\n"):
        m = re.match(r'^(.+?):(\d+):(\d+):\s+(\w+)\s+\[(.*?)\]\s+(.*)$', line)
        if m:
            fpath, lineno, col, sev, code, msg = m.groups()
            findings.append({
                "tool": "ruff",
                "file": os.path.normpath(fpath),
                "line": int(lineno),
                "message": f"[{code}] {msg.strip()}",
                "severity": sev.strip().lower(),
                "effort": EFFORT_MAP.get(sev.strip().lower(), "medium"),
                "risk": RISK_MAP.get(sev.strip().lower(), "medium"),
                "confidence": "high",
                "fix": None,
            })
    return findings


def log_tool_result(tool, stdout, returncode):
    by_sev = {"critical": 0, "error": 0, "warning": 0, "info": 0}
    for line in stdout.split("\n"):
        for sev in by_sev:
            if sev in line.lower():
                by_sev[sev] += 1
    return {
        "tool": tool,
        "exit_code": returncode,
        "findings_count": len(stdout.split("\n")) if stdout.strip() else 0,
        "severity_guess": by_sev,
    }


def audit_module(name, mod_path):
    results = []
    tool_results = []

    # go vet
    out, rc = run_cmd(["go", "vet", "./..."], mod_path)
    findings = parse_go_vet(out)
    for f in findings:
        f["module"] = name
    results.extend(findings)
    tool_results.append(log_tool_result(f"{name}/go vet", out, rc))

    # golangci-lint (se disponível)
    out, rc = run_cmd(["golangci-lint", "run", "./..."], mod_path)
    findings = parse_golangci_lint(out)
    for f in findings:
        f["module"] = name
    results.extend(findings)
    tool_results.append(log_tool_result(f"{name}/golangci-lint", out, rc))

    return results, tool_results


def audit_python_module(name, py_path):
    results = []
    tool_results = []

    out, rc = run_cmd(
        [sys.executable, "-m", "ruff", "check", "."],
        py_path,
    )
    findings = parse_ruff(out)
    for f in findings:
        f["module"] = name
    results.extend(findings)
    tool_results.append(log_tool_result(f"{name}/ruff", out, rc))

    return results, tool_results


def generate_fix_suggestions(findings):
    fixes = {}
    suggestions = {
        "gosec": "Adicionar tratamento de erro ou validacao de input",
        "errcheck": "Adicionar `if err != nil` para tratar erro retornado",
        "ineffassign": "Remover atribuicao inutil ou usar `_`",
        "E": "Ajustar formatacao conforme PEP 8",
        "F": "Remover import nao utilizado ou definir nome nao utilizado",
        "N": "Renomear para seguir convencao PEP 8",
        "S100": "Simplificar usando construcao mais idiomatica",
        "SA": "Corrigir bug potencial ou erro de logica",
    }
    for f in findings:
        key = f"{f['file']}:{f['line']}"
        matched = None
        for code, suggestion in suggestions.items():
            if code in f.get("message", ""):
                matched = suggestion
                break
        if matched:
            fixes[key] = matched
    return fixes


def identify_risk(findings):
    high_risk_files = {}
    for f in findings:
        if f.get("severity") in ("critical", "error"):
            fpath = f["file"]
            if fpath not in high_risk_files:
                high_risk_files[fpath] = {"count": 0, "issues": []}
            high_risk_files[fpath]["count"] += 1
            high_risk_files[fpath]["issues"].append(f["message"])
    return high_risk_files


def main():
    parser = argparse.ArgumentParser(
        description="audit-report — Relatorio consolidado de qualidade"
    )
    parser.add_argument("--format", "-f", choices=["terminal", "json"],
                        default="terminal")
    parser.add_argument("--module", "-m", help="Module specifico (agent-go, core-api-go, automation-python)")
    parser.add_argument("--exit-code", action="store_true",
                        help="Exit 1 se encontrar issues severas")
    args = parser.parse_args()

    all_findings = []
    all_tool_results = []

    modules = []
    if args.module:
        if args.module == "agent-go":
            modules.append(("agent-go", os.path.join(ROOT, "agent-go"), "go"))
        elif args.module == "core-api-go":
            modules.append(("core-api-go", os.path.join(ROOT, "core-api-go"), "go"))
        elif args.module == "automation-python":
            modules.append(("automation-python", os.path.join(ROOT, "automation-python"), "py"))
    else:
        for name in ("agent-go", "core-api-go"):
            p = os.path.join(ROOT, name)
            if os.path.isdir(p):
                modules.append((name, p, "go"))
        for name in ("automation-python",):
            p = os.path.join(ROOT, name)
            if os.path.isdir(p):
                modules.append((name, p, "py"))

    for name, path, lang in modules:
        if lang == "go":
            findings, tresults = audit_module(name, path)
        else:
            findings, tresults = audit_python_module(name, path)
        all_findings.extend(findings)
        all_tool_results.extend(tresults)

    fixes = generate_fix_suggestions(all_findings)
    high_risk = identify_risk(all_findings)

    report = {
        "tool": "audit-report",
        "version": "1.0.0",
        "modules": args.module or "todos",
        "summary": {
            "total_findings": len(all_findings),
            "by_severity": {},
            "by_effort": {},
            "high_risk_files": len(high_risk),
        },
        "tool_results": all_tool_results,
        "high_risk_files": high_risk,
        "findings": all_findings,
        "fix_suggestions": fixes,
    }

    for f in all_findings:
        sev = f.get("severity", "unknown")
        report["summary"]["by_severity"][sev] = \
            report["summary"]["by_severity"].get(sev, 0) + 1
        eff = f.get("effort", "medium")
        report["summary"]["by_effort"][eff] = \
            report["summary"]["by_effort"].get(eff, 0) + 1

    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        s = report["summary"]
        print(f"\n{'='*60}")
        print(f"AUDIT REPORT — Relatorio Consolidado de Qualidade")
        print(f"{'='*60}")
        print(f"  Modulos:     {report['modules']}")
        print(f"  Total issues: {s['total_findings']}")
        print(f"  Severidades:  ", end="")
        for sev, count in sorted(s["by_severity"].items()):
            print(f"{sev}={count} ", end="")
        print()
        print(f"  Esforco:      ", end="")
        for eff, count in sorted(s["by_effort"].items()):
            print(f"{eff}={count} ", end="")
        print()
        print(f"  Arquivos risco: {s['high_risk_files']}")
        print(f"  Sugestoes fix:  {len(fixes)}")
        print(f"{'='*60}")

        if all_findings:
            print(f"\n-- Top Issues por Severidade --")
            for sev in ("critical", "error", "warning"):
                for f in all_findings:
                    if f.get("severity") == sev:
                        print(f"  [{sev.upper()}] {f['module']} {f['file']}:{f['line']}")
                        print(f"         {f['message'][:100]}")
                        key = f"{f['file']}:{f['line']}"
                        if key in fixes:
                            print(f"         Fix: {fixes[key]}")

        if high_risk:
            print(f"\n-- Arquivos de Alto Risco --")
            for fpath, info in list(high_risk.items())[:10]:
                print(f"  {fpath}: {info['count']} issues")

        print(f"\n{'='*60}\n")

    if args.exit_code and all_findings:
        critical = sum(1 for f in all_findings if f.get("severity") in ("critical", "error"))
        if critical > 0:
            sys.exit(1)


if __name__ == "__main__":
    main()
