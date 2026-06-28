import json
import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.alert import Alert, Host


def test_host_defaults():
    h = Host()
    assert h.id == ""
    assert h.ip == ""
    assert h.hostname == ""


def test_host_custom():
    h = Host("h1", "10.0.0.1", "server01")
    assert h.id == "h1"
    assert h.ip == "10.0.0.1"
    assert h.hostname == "server01"


def test_host_to_dict():
    h = Host("h1", "10.0.0.1", "server01")
    d = h.to_dict()
    assert d["id"] == "h1"
    assert d["ip"] == "10.0.0.1"
    assert d["hostname"] == "server01"


def test_alert_defaults():
    a = Alert("rule1", "high", "sigma")
    assert a.rule_name == "rule1"
    assert a.severity == "high"
    assert a.source == "sigma"
    assert a.status == "new"
    assert a.iocs == []
    assert a.host.id == ""


def test_alert_with_iocs():
    host = Host("h1", "10.0.0.1", "server01")
    a = Alert("rule1", "critical", "sigma", ["10.0.0.1", "evil.com"], host)
    assert len(a.iocs) == 2
    assert a.host.id == "h1"


def test_alert_uuid():
    a1 = Alert("r1", "low", "test")
    a2 = Alert("r2", "low", "test")
    assert a1.alert_id != a2.alert_id


def test_alert_is_valid_uuid():
    a = Alert("r1", "low", "test")
    uuid.UUID(a.alert_id)


def test_alert_timestamp_iso8601():
    a = Alert("r1", "low", "test")
    assert "T" in a.timestamp
    assert a.timestamp.endswith("Z") or "+" in a.timestamp


def test_alert_to_dict():
    host = Host("h1", "10.0.0.1", "server01")
    a = Alert("rule1", "high", "sigma", ["10.0.0.1"], host)
    d = a.to_dict()
    assert d["rule_name"] == "rule1"
    assert d["severity"] == "high"
    assert d["host"]["id"] == "h1"
    assert d["iocs"] == ["10.0.0.1"]


def test_alert_to_json():
    a = Alert("r1", "low", "test")
    j = a.to_json()
    parsed = json.loads(j)
    assert parsed["rule_name"] == "r1"
    assert parsed["severity"] == "low"


def test_alert_status_new_by_default():
    a = Alert("r1", "medium", "sigma")
    assert a.status == "new"


def test_host_empty_to_dict():
    h = Host()
    d = h.to_dict()
    assert d == {"id": "", "ip": "", "hostname": ""}
