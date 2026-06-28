import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from threat_intel.ioc_store import IOCEntry, IOCStore


def test_ioc_store_empty():
    s = IOCStore()
    assert s.count() == 0
    assert s.match("1.2.3.4") is None


def test_ioc_store_add():
    s = IOCStore()
    s.add("192.168.1.1", "ip-dst")
    assert s.count() == 1
    assert s.match("192.168.1.1") is not None


def test_ioc_store_ip_match():
    s = IOCStore()
    s.add("192.168.1.0/24", "ip-dst")
    assert s.match("192.168.1.50") is not None
    assert s.match("10.0.0.1") is None


def test_ioc_store_domain_match():
    s = IOCStore()
    s.add("evil.com", "domain")
    assert s.match("evil.com") is not None
    assert s.match("sub.evil.com") is not None
    assert s.match("notevil.com") is None


def test_ioc_store_domain_in_text():
    s = IOCStore()
    s.add("evil.com", "domain")
    assert s.match("connecting to evil.com here") is not None


def test_ioc_store_ip_in_text():
    s = IOCStore()
    s.add("10.0.0.5", "ip-dst")
    assert s.match("connection from 10.0.0.5:443") is not None


def test_ioc_store_hash_match():
    s = IOCStore()
    s.add("d41d8cd98f00b204e9800998ecf8427e", "md5")
    assert s.match("d41d8cd98f00b204e9800998ecf8427e") is not None
    assert s.match("00000000000000000000000000000000") is None


def test_ioc_store_url_match():
    s = IOCStore()
    s.add("https://evil.com/payload", "url")
    assert s.match("https://evil.com/payload") is not None


def test_ioc_store_batch_add():
    s = IOCStore()
    s.add_batch([
        {"value": "1.1.1.1", "ioc_type": "ip-dst"},
        {"value": "2.2.2.2", "ioc_type": "ip-dst"},
        {"value": "bad.com", "ioc_type": "domain"},
    ])
    assert s.count() == 3


def test_ioc_store_max_size():
    s = IOCStore(max_size=5)
    for i in range(10):
        s.add(f"10.0.0.{i}", "ip-dst")
    assert s.count() <= 5


def test_ioc_store_remove_expired():
    s = IOCStore(default_ttl=0)
    s.add("1.2.3.4", "ip-dst")
    import time
    time.sleep(0.01)
    removed = s.remove_expired()
    assert removed >= 1
    assert s.count() == 0


def test_ioc_store_match_event():
    s = IOCStore()
    s.add("evil.com", "domain")
    s.add("10.0.0.5", "ip-dst")
    event = {"msg": "connecting to evil.com", "ip": "10.0.0.5"}
    matches = s.match_event(event)
    assert len(matches) >= 2


def test_ioc_entry_slots():
    e = IOCEntry("1.2.3.4", "ip-dst", source="test", tlp="amber", tags=["botnet"])
    assert e.value == "1.2.3.4"
    assert e.type == "ip-dst"
    assert e.source == "test"
    assert e.tlp == "amber"
    assert e.tags == ["botnet"]


def test_ioc_store_clear():
    s = IOCStore()
    s.add("1.2.3.4", "ip-dst")
    s.clear()
    assert s.count() == 0


def test_ioc_store_dedup():
    s = IOCStore()
    s.add("1.2.3.4", "ip-dst")
    s.add("1.2.3.4", "ip-dst")
    assert s.count() == 1


def test_misp_client_parse_json():
    from threat_intel.misp_client import MISPClient
    data = {
        "Event": {
            "Attribute": [
                {"type": "ip-dst", "value": "5.5.5.5", "to_ids": True, "Tag": []},
                {"type": "domain", "value": "bad.net", "to_ids": True, "Tag": [{"name": "tlp:green"}]},
                {"type": "md5", "value": "xxx", "to_ids": False, "Tag": []},
            ]
        }
    }
    iocs = MISPClient._parse_misp_json(data)
    assert len(iocs) == 2
    assert iocs[0]["value"] == "5.5.5.5"
    assert iocs[1]["value"] == "bad.net"
    assert iocs[1]["tlp"] == "green"
