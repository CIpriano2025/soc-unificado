import os
import sys

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.rules_loader import RulesLoader


def _validate_custom_rule(fname, data):
    assert "name" in data, f"{fname} missing 'name'"
    assert "severity" in data, f"{fname} missing 'severity'"
    assert data["severity"] in ("low", "medium", "high", "critical"), \
        f"{fname} invalid severity: {data['severity']}"
    assert "conditions" in data, f"{fname} missing 'conditions'"
    assert len(data["conditions"]) > 0, f"{fname} has no conditions"
    for c in data["conditions"]:
        assert "field" in c, f"{fname} condition missing 'field'"
        assert "op" in c, f"{fname} condition missing 'op'"
        assert c["op"] in ("contains", "eq", "re", "ne"), \
            f"{fname} invalid operator: {c['op']}"
        assert "value" in c, f"{fname} condition missing 'value'"


def _validate_sigma_rule(fname, data):
    assert "title" in data, f"{fname} missing 'title'"
    assert "detection" in data, f"{fname} missing 'detection'"
    assert "condition" in data.get("detection", {}), f"{fname} missing 'detection.condition'"
    assert "level" in data, f"{fname} missing 'level'"
    assert data["level"] in ("informational", "low", "medium", "high", "critical"), \
        f"{fname} invalid level: {data['level']}"


def test_all_rule_files_are_valid_yaml():
    rules_dir = os.path.join(os.path.dirname(__file__), "..", "detection", "rules")
    count = 0
    errors = []
    for fname in sorted(os.listdir(rules_dir)):
        if not fname.endswith((".yml", ".yaml")):
            continue
        path = os.path.join(rules_dir, fname)
        try:
            with open(path) as f:
                data = yaml.safe_load(f)
            assert data is not None, f"{fname} is empty"
            if "detection" in data:
                _validate_sigma_rule(fname, data)
            else:
                _validate_custom_rule(fname, data)
            count += 1
        except Exception as e:
            errors.append(f"{fname}: {e}")
    assert len(errors) == 0, "Erros em regras:\n" + "\n".join(errors)
    assert count > 0, "Nenhuma regra encontrada"


def test_all_rules_load_via_loader():
    rules_dir = os.path.join(os.path.dirname(__file__), "..", "detection", "rules")
    loader = RulesLoader(rules_dir)
    rules = loader.load_all()
    assert len(rules) > 0
    names = [r.name for r in rules]
    assert len(names) == len(set(names)), f"Regras duplicadas: {[n for n in names if names.count(n) > 1]}"


def test_rule_minimum_count():
    rules_dir = os.path.join(os.path.dirname(__file__), "..", "detection", "rules")
    loader = RulesLoader(rules_dir)
    rules = loader.load_all()
    assert len(rules) >= 12, f"Menos de 12 regras: {len(rules)}"


def test_rule_severities_balanced():
    rules_dir = os.path.join(os.path.dirname(__file__), "..", "detection", "rules")
    loader = RulesLoader(rules_dir)
    rules = loader.load_all()
    sevs = {}
    for r in rules:
        sevs[r.severity] = sevs.get(r.severity, 0) + 1
    assert sevs.get("critical", 0) >= 3, f"Poucas regras critical: {sevs.get('critical', 0)}"
    assert sevs.get("high", 0) >= 5, f"Poucas regras high: {sevs.get('high', 0)}"


def test_no_multi_doc_yaml():
    rules_dir = os.path.join(os.path.dirname(__file__), "..", "detection", "rules")
    for fname in os.listdir(rules_dir):
        if not fname.endswith((".yml", ".yaml")):
            continue
        path = os.path.join(rules_dir, fname)
        with open(path) as f:
            content = f.read()
        if "---" in content.replace("\n---", "", 1):
            docs = list(yaml.safe_load_all(content))
            assert len(docs) == 1, f"{fname} has {len(docs)} YAML documents (use one per file)"
