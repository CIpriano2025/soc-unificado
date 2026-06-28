import os
import sys
import tempfile

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.rules_loader import Rule, RulesLoader


def make_rule_file(rules_dir, filename, content):
    path = os.path.join(rules_dir, filename)
    with open(path, "w") as f:
        yaml.dump(content, f)
    return path


def test_rule_match_contains():
    r = Rule("test", "high", [{"field": "exe", "op": "contains", "value": "sshd"}], "sigma")
    assert r.match({"exe": "/usr/sbin/sshd"})
    assert not r.match({"exe": "/usr/sbin/cron"})


def test_rule_match_eq():
    r = Rule("test", "high", [{"field": "severity", "op": "eq", "value": "critical"}], "sigma")
    assert r.match({"severity": "critical"})
    assert not r.match({"severity": "high"})


def test_rule_match_re():
    r = Rule("test", "high", [{"field": "msg", "op": "re", "value": "Failed.*password"}], "sigma")
    assert r.match({"msg": "Failed password for root"})
    assert not r.match({"msg": "Accepted password for root"})


def test_rule_match_ne():
    r = Rule("test", "high", [{"field": "user", "op": "ne", "value": "root"}], "sigma")
    assert r.match({"user": "admin"})
    assert not r.match({"user": "root"})


def test_rule_match_and_conditions():
    r = Rule("test", "high", [
        {"field": "exe", "op": "contains", "value": "sshd"},
        {"field": "msg", "op": "contains", "value": "Failed password"},
    ], "sigma")
    assert r.match({"exe": "/usr/sbin/sshd", "msg": "Failed password for root"})
    assert not r.match({"exe": "/usr/sbin/sshd", "msg": "Accepted password for root"})
    assert not r.match({"exe": "/usr/sbin/cron", "msg": "Failed password for root"})


def test_rule_missing_field():
    r = Rule("test", "high", [{"field": "nonexistent", "op": "contains", "value": "x"}], "sigma")
    assert not r.match({"exe": "sshd"})


def test_rules_loader_empty_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        assert rules == []


def test_rules_loader_single_rule():
    with tempfile.TemporaryDirectory() as tmpdir:
        make_rule_file(tmpdir, "test_rule.yml", {
            "title": "Test Rule",
            "name": "test_rule",
            "severity": "high",
            "conditions": [{"field": "exe", "op": "contains", "value": "sshd"}],
            "source": "sigma",
        })
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        assert len(rules) == 1
        assert rules[0].name == "test_rule"
        assert rules[0].severity == "high"


def test_rules_loader_multiple_rules():
    with tempfile.TemporaryDirectory() as tmpdir:
        make_rule_file(tmpdir, "rule1.yml", {
            "title": "Rule 1",
            "name": "rule1",
            "severity": "high",
            "conditions": [{"field": "exe", "op": "contains", "value": "sshd"}],
            "source": "sigma",
        })
        make_rule_file(tmpdir, "rule2.yml", {
            "title": "Rule 2",
            "name": "rule2",
            "severity": "low",
            "conditions": [{"field": "exe", "op": "contains", "value": "cron"}],
            "source": "sigma",
        })
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        assert len(rules) == 2


def test_rule_case_insensitive():
    r = Rule("test", "high", [{"field": "msg", "operator": "contains", "value": "FAILED"}], "sigma")
    assert r.match({"msg": "failed password"})


def test_rules_sorted_by_name():
    with tempfile.TemporaryDirectory() as tmpdir:
        make_rule_file(tmpdir, "z_rule.yml", {
            "name": "z_rule", "severity": "low",
            "conditions": [], "source": "sigma",
        })
        make_rule_file(tmpdir, "a_rule.yml", {
            "name": "a_rule", "severity": "high",
            "conditions": [], "source": "sigma",
        })
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        names = [r.name for r in rules]
        assert names == sorted(names)
