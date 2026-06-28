import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from detection.opensearch import ECS_TO_ORIGINAL, FLATTEN_MAP, OpenSearchReader


def test_ecs_to_original_keys():
    assert ECS_TO_ORIGINAL["process.executable"] == "exe"
    assert ECS_TO_ORIGINAL["message"] == "msg"
    assert ECS_TO_ORIGINAL["host.ip"] == "ip"
    assert ECS_TO_ORIGINAL["host.hostname"] == "hostname"


def test_flatten_map_extracts_nested():
    doc = {
        "process": {"executable": "/usr/sbin/sshd"},
        "host": {"ip": "10.0.0.1", "hostname": "srv01"},
        "user": {"name": "root"},
        "network": {"direction": "inbound"},
    }
    assert FLATTEN_MAP["process.executable"](doc) == "/usr/sbin/sshd"
    assert FLATTEN_MAP["host.ip"](doc) == "10.0.0.1"
    assert FLATTEN_MAP["host.hostname"](doc) == "srv01"
    assert FLATTEN_MAP["user.name"](doc) == "root"
    assert FLATTEN_MAP["network.direction"](doc) == "inbound"


def test_flatten_map_missing_fields():
    doc = {}
    assert FLATTEN_MAP["host.ip"](doc) == ""
    assert FLATTEN_MAP["host.hostname"](doc) == ""
    assert FLATTEN_MAP["user.name"](doc) == ""


def test_open_search_reader_defaults():
    with tempfile.TemporaryDirectory() as tmp:
        reader = OpenSearchReader(bookmark_path=os.path.join(tmp, "bm.json"))
        assert reader.host == "http://localhost:9200"
        assert reader.index == "logs-generic"
        assert reader.poll_interval == 5
        assert reader.max_docs == 500
        assert reader.bookmark == {"last_timestamp": None, "last_id": None}


def test_open_search_reader_custom():
    reader = OpenSearchReader(
        host="http://os:9200",
        index="custom-logs",
        poll_interval=10,
        max_docs=100,
    )
    assert reader.host == "http://os:9200"
    assert reader.index == "custom-logs"
    assert reader.poll_interval == 10
    assert reader.max_docs == 100


def test_load_bookmark_not_found():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "nonexistent.json")
        reader = OpenSearchReader(bookmark_path=path)
        assert reader.bookmark == {"last_timestamp": None, "last_id": None}


def test_load_bookmark_valid():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "bookmark.json")
        with open(path, "w") as f:
            json.dump({"last_timestamp": "2026-06-27T16:00:00Z", "last_id": "abc123"}, f)
        reader = OpenSearchReader(bookmark_path=path)
        assert reader.bookmark["last_timestamp"] == "2026-06-27T16:00:00Z"
        assert reader.bookmark["last_id"] == "abc123"


def test_save_bookmark():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "subdir", "bookmark.json")
        reader = OpenSearchReader(bookmark_path=path)
        reader._save_bookmark("2026-06-27T17:00:00Z", "def456")
        with open(path) as f:
            data = json.load(f)
        assert data["last_timestamp"] == "2026-06-27T17:00:00Z"
        assert data["last_id"] == "def456"


sample_hit = {
    "_index": "logs-generic-000001",
    "_id": "doc123",
    "_source": {
        "@timestamp": "2026-06-27T16:00:00Z",
        "process": {"executable": "/usr/sbin/sshd"},
        "message": "Failed password for root from 10.0.0.5",
        "host": {"ip": "10.0.0.5", "hostname": "srv05"},
        "user": {"name": "root"},
        "network": {"direction": "inbound"},
    },
}


def test_map_ecs_full():
    reader = OpenSearchReader()
    event = reader._map_ecs(sample_hit)
    assert event["exe"] == "/usr/sbin/sshd"
    assert event["msg"] == "Failed password for root from 10.0.0.5"
    assert event["ip"] == "10.0.0.5"
    assert event["hostname"] == "srv05"
    assert event["user"] == "root"
    assert event["direction"] == "inbound"
    assert event["@timestamp"] == "2026-06-27T16:00:00Z"
    assert event["_id"] == "doc123"


def test_map_ecs_flat_source():
    hit = {
        "_id": "flat456",
        "_source": {
            "@timestamp": "2026-06-27T17:00:00Z",
            "process.executable": "/usr/bin/cron",
            "message": "cron job started",
            "host.ip": "10.0.0.1",
            "host.hostname": "srv01",
            "user.name": "daemon",
            "network.direction": "unknown",
        },
    }
    reader = OpenSearchReader()
    event = reader._map_ecs(hit)
    assert event["exe"] == "/usr/bin/cron"
    assert event["hostname"] == "srv01"
    assert event["user"] == "daemon"


def test_map_ecs_empty_source():
    reader = OpenSearchReader()
    assert reader._map_ecs({}) is None


def test_health_ok():
    reader = OpenSearchReader()
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({
        "status": "green", "number_of_nodes": 1,
        "active_shards": 5,
    }).encode()

    with patch("urllib.request.urlopen", return_value=mock_resp):
        result = reader.health()
        assert result["status"] == "green"
        assert result["nodes"] == 1


def test_health_error():
    reader = OpenSearchReader()
    with patch("urllib.request.urlopen", side_effect=Exception("connection refused")):
        result = reader.health()
        assert "error" in result


def test_search_success():
    reader = OpenSearchReader()
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({
        "hits": {"hits": [sample_hit]}
    }).encode()

    with patch("urllib.request.urlopen", return_value=mock_resp):
        result = reader._search({"query": {"match_all": {}}})
        assert result["hits"]["hits"][0]["_id"] == "doc123"


def test_search_http_error():
    reader = OpenSearchReader()
    with patch("urllib.request.urlopen", side_effect=urllib.error.HTTPError(
            "http://x", 500, "Internal Error", {}, None)):
        result = reader._search({"query": {"match_all": {}}})
        assert result is None


def test_search_connection_error():
    reader = OpenSearchReader()
    with patch("urllib.request.urlopen", side_effect=Exception("timeout")):
        result = reader._search({"query": {"match_all": {}}})
        assert result is None


def test_poll_events_yields_mapped():
    reader = OpenSearchReader()
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({
        "hits": {"hits": [sample_hit]}
    }).encode()

    with tempfile.TemporaryDirectory() as tmp:
        reader.bookmark_path = os.path.join(tmp, "bookmark.json")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            events = list(reader.poll_events())
            assert len(events) == 1
            assert events[0]["exe"] == "/usr/sbin/sshd"
            assert events[0]["ip"] == "10.0.0.5"

        with open(reader.bookmark_path) as f:
            saved = json.load(f)
            assert saved["last_timestamp"] == "2026-06-27T16:00:00Z"
            assert saved["last_id"] == "doc123"


def test_poll_events_empty_response():
    reader = OpenSearchReader()
    mock_resp = MagicMock()
    mock_resp.read.return_value = json.dumps({"hits": {"hits": []}}).encode()

    with tempfile.TemporaryDirectory() as tmp:
        reader.bookmark_path = os.path.join(tmp, "bookmark.json")
        with patch("urllib.request.urlopen", return_value=mock_resp):
            events = list(reader.poll_events())
            assert events == []


class TestSearchBody(unittest.TestCase):
    def setUp(self):
        self.reader = OpenSearchReader()

    @patch("detection.opensearch.OpenSearchReader._search")
    def test_query_excludes_processed(self, mock_search):
        mock_search.return_value = {"hits": {"hits": []}}
        list(self.reader.poll_events())
        body = mock_search.call_args[0][0]
        assert body["query"]["bool"]["must_not"] == [{"exists": {"field": "soc_processed"}}]

    @patch("detection.opensearch.OpenSearchReader._search")
    def test_query_with_bookmark(self, mock_search):
        mock_search.return_value = {"hits": {"hits": []}}
        self.reader.bookmark["last_timestamp"] = "2026-06-27T15:00:00Z"
        list(self.reader.poll_events())
        body = mock_search.call_args[0][0]
        assert body["query"]["bool"]["must"] == [
            {"range": {"@timestamp": {"gt": "2026-06-27T15:00:00Z"}}}
        ]

    @patch("detection.opensearch.OpenSearchReader._search")
    def test_query_sort(self, mock_search):
        mock_search.return_value = {"hits": {"hits": []}}
        list(self.reader.poll_events())
        body = mock_search.call_args[0][0]
        assert body["sort"] == [{"@timestamp": "asc"}]

    @patch("detection.opensearch.OpenSearchReader._search")
    def test_query_size(self, mock_search):
        mock_search.return_value = {"hits": {"hits": []}}
        list(self.reader.poll_events())
        body = mock_search.call_args[0][0]
        assert body["size"] == 500

    @patch("detection.opensearch.OpenSearchReader._search")
    def test_query_with_poll_returns_callback(self, mock_search):
        mock_search.return_value = {"hits": {"hits": [sample_hit]}}
        results = []
        self.reader.run_forever = lambda cb: (
            list(cb(e) for e in self.reader.poll_events())
        )
        self.reader.run_forever(lambda e: results.append(e))
        assert len(results) == 1
