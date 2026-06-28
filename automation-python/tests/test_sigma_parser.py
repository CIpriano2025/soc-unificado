import os
import sys
import tempfile

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.rules_loader import RulesLoader
from detection.sigma_parser import SigmaRule

SAMPLE_RULE = {
    "title": "Test SSH Brute Force",
    "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "status": "test",
    "description": "Detects SSH brute force attempts",
    "author": "SOC V2.0",
    "logsource": {"product": "linux", "service": "auth"},
    "detection": {
        "selection":
            {"exe|contains": "sshd", "msg|contains": "Failed password"},
        "condition": "selection",
    },
    "level": "high",
    "tags": ["attack.credential_access", "attack.t1110"],
}


def test_sigma_rule_basic_match():
    rule = SigmaRule(SAMPLE_RULE)
    assert rule.name == "test_ssh_brute_force"
    assert rule.severity == "high"
    assert rule.rule_id == "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    assert rule.title == "Test SSH Brute Force"
    assert rule.match({"exe": "sshd", "msg": "Failed password for root"})


def test_sigma_rule_no_match():
    rule = SigmaRule(SAMPLE_RULE)
    assert not rule.match({"exe": "sshd", "msg": "Accepted password for root"})


def test_sigma_rule_missing_field():
    rule = SigmaRule(SAMPLE_RULE)
    assert not rule.match({"exe": "sshd"})


def test_sigma_rule_or_condition():
    rule = SigmaRule({
        "title": "Test OR Rule",
        "detection": {
            "sel1": {"exe|contains": "sshd"},
            "sel2": {"exe|contains": "cron"},
            "condition": "sel1 or sel2",
        },
        "level": "medium",
    })
    assert rule.match({"exe": "sshd"})
    assert rule.match({"exe": "cron"})
    assert not rule.match({"exe": "bash"})


def test_sigma_rule_and_condition():
    rule = SigmaRule({
        "title": "Test AND Rule",
        "detection": {
            "sel1": {"exe|contains": "sshd"},
            "sel2": {"msg|contains": "Failed"},
            "condition": "sel1 and sel2",
        },
        "level": "high",
    })
    assert rule.match({"exe": "sshd", "msg": "Failed password"})
    assert not rule.match({"exe": "sshd", "msg": "Accepted password"})
    assert not rule.match({"exe": "cron", "msg": "Failed password"})


def test_sigma_rule_not_condition():
    rule = SigmaRule({
        "title": "Test NOT Rule",
        "detection": {
            "selection":
                {"exe|contains": "sshd", "msg|contains": "Failed"},
            "condition": "not selection",
        },
        "level": "low",
    })
    assert rule.match({"exe": "sshd", "msg": "Accepted password"})
    assert not rule.match({"exe": "sshd", "msg": "Failed password"})


def test_sigma_rule_all_of_them():
    rule = SigmaRule({
        "title": "Test All Of",
        "detection": {
            "sel1": {"exe|contains": "sshd"},
            "sel2": {"msg|contains": "Failed"},
            "sel3": {"user|contains": "root"},
            "condition": "all of them",
        },
        "level": "high",
    })
    assert rule.match({"exe": "sshd", "msg": "Failed password", "user": "root"})
    assert not rule.match({"exe": "sshd", "msg": "Failed password"})


def test_sigma_rule_one_of_them():
    rule = SigmaRule({
        "title": "Test One Of",
        "detection": {
            "sel1": {"exe|contains": "sshd"},
            "sel2": {"exe|contains": "cron"},
            "condition": "1 of them",
        },
        "level": "medium",
    })
    assert rule.match({"exe": "sshd"})
    assert rule.match({"exe": "cron"})
    assert not rule.match({"exe": "bash"})


def test_sigma_rule_glob_pattern():
    rule = SigmaRule({
        "title": "Test Glob Pattern",
        "detection": {
            "selection1":
                {"exe|contains": "sshd", "msg|contains": "Failed"},
            "selection2":
                {"exe|contains": "sshd", "msg|contains": "Accepted"},
            "condition": "1 of selection*",
        },
        "level": "high",
    })
    assert rule.match({"exe": "sshd", "msg": "Failed password"})
    assert rule.match({"exe": "sshd", "msg": "Accepted password"})
    assert not rule.match({"exe": "cron", "msg": "Failed password"})


def test_sigma_rule_startswith():
    rule = SigmaRule({
        "title": "Test Starts With",
        "detection": {
            "selection":
                {"path|startswith": "/etc/", "exe|contains": "cat"},
            "condition": "selection",
        },
        "level": "medium",
    })
    assert rule.match({"path": "/etc/shadow", "exe": "cat"})
    assert not rule.match({"path": "/tmp/file", "exe": "cat"})


def test_sigma_rule_endswith():
    rule = SigmaRule({
        "title": "Test Ends With",
        "detection": {
            "selection":
                {"path|endswith": ".ssh", "exe|contains": "cat"},
            "condition": "selection",
        },
        "level": "medium",
    })
    assert rule.match({"path": "/root/.ssh", "exe": "cat"})
    assert not rule.match({"path": "/root/.bashrc", "exe": "cat"})


def test_sigma_rule_regex():
    rule = SigmaRule({
        "title": "Test Regex",
        "detection": {
            "selection":
                {"msg|re": "Failed.*password.*root"},
            "condition": "selection",
        },
        "level": "high",
    })
    assert rule.match({"msg": "Failed password for root"})
    assert not rule.match({"msg": "Failed password for admin"})


def test_sigma_rule_multiple_values():
    rule = SigmaRule({
        "title": "Test Multiple Values",
        "detection": {
            "selection":
                {"exe|contains|all": ["sshd", "sudo"]},
            "condition": "selection",
        },
        "level": "medium",
    })
    assert rule.match({"exe": "sshd-sudo"})
    assert not rule.match({"exe": "sshd"})


def test_sigma_rule_nested_field():
    rule = SigmaRule({
        "title": "Test Nested Field",
        "detection": {
            "selection":
                {"host.ip|eq": "192.168.1.1", "msg|contains": "Failed"},
            "condition": "selection",
        },
        "level": "medium",
    })
    assert rule.match({"host": {"ip": "192.168.1.1"}, "msg": "Failed password"})
    assert not rule.match({"host": {"ip": "10.0.0.1"}, "msg": "Failed password"})


def test_sigma_rule_case_insensitive():
    rule = SigmaRule(SAMPLE_RULE)
    assert rule.match({"exe": "SSHD", "msg": "FAILED PASSWORD for root"})


def test_sigma_loader_loads_rules():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "test_rule.yml")
        with open(path, "w") as f:
            yaml.dump(SAMPLE_RULE, f)
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        assert len(rules) == 1
        assert rules[0].name == "test_ssh_brute_force"


def test_sigma_loader_invalid_yaml():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "bad.yml")
        with open(path, "w") as f:
            f.write("{{invalid yaml: [}")
        loader = RulesLoader(tmpdir)
        rules = loader.load_all()
        assert len(rules) == 0


def test_sigma_rule_informational_level():
    rule = SigmaRule({
        "title": "Info",
        "detection": {"selection": {"exe|contains": "info"}, "condition": "selection"},
        "level": "informational",
    })
    assert rule.severity == "low"


def test_sigma_rule_critical_level():
    rule = SigmaRule({
        "title": "Crit",
        "detection": {"selection": {"exe|contains": "crit"}, "condition": "selection"},
        "level": "critical",
    })
    assert rule.severity == "critical"
