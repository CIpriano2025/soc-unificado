import json
import logging
import os
import time
import urllib.error
import urllib.request

log = logging.getLogger("opensearch")

ECS_TO_ORIGINAL = {
    "process.executable": "exe",
    "message": "msg",
    "host.ip": "ip",
    "host.hostname": "hostname",
    "user.name": "user",
    "network.direction": "direction",
    "@timestamp": "@timestamp",
}

FLATTEN_MAP = {
    "process.executable": lambda d: d.get("process", {}).get("executable", ""),
    "host.ip": lambda d: d.get("host", {}).get("ip", ""),
    "host.hostname": lambda d: d.get("host", {}).get("hostname", ""),
    "user.name": lambda d: d.get("user", {}).get("name", ""),
    "network.direction": lambda d: d.get("network", {}).get("direction", ""),
}


class OpenSearchReader:
    def __init__(self, host="http://localhost:9200", index="logs-generic",
                 bookmark_path=None, poll_interval=5, max_docs=500):
        self.host = host.rstrip("/")
        self.index = index
        self.bookmark_path = bookmark_path or os.path.join(
            os.path.dirname(__file__), "..", "data", "os_bookmark.json"
        )
        self.poll_interval = poll_interval
        self.max_docs = max_docs
        self.bookmark = self._load_bookmark()

    def _load_bookmark(self):
        try:
            with open(self.bookmark_path) as f:
                data = json.load(f)
                log.info(f"Bookmark carregado: {data.get('last_timestamp')}")
                return data
        except (FileNotFoundError, json.JSONDecodeError):
            log.info("Bookmark nao encontrado — iniciando do comeco")
            return {"last_timestamp": None, "last_id": None}

    def _save_bookmark(self, ts, doc_id):
        try:
            os.makedirs(os.path.dirname(self.bookmark_path), exist_ok=True)
            with open(self.bookmark_path, "w") as f:
                json.dump({"last_timestamp": ts, "last_id": doc_id}, f)
        except Exception as e:
            log.error(f"Erro salvando bookmark: {e}")

    def _map_ecs(self, doc):
        source = doc.get("_source", doc)
        if not source:
            return None

        def _get_field(src, ecs_field):
            if ecs_field in FLATTEN_MAP:
                val = FLATTEN_MAP[ecs_field](src)
                if val:
                    return val
            val = src.get(ecs_field, "")
            if not val and "." in ecs_field:
                parts = ecs_field.split(".")
                obj = src
                for p in parts:
                    if isinstance(obj, dict):
                        obj = obj.get(p, "")
                    else:
                        obj = ""
                val = obj
            return val

        event = {}
        for ecs_field, original_field in ECS_TO_ORIGINAL.items():
            event[original_field] = _get_field(source, ecs_field)

        event["_id"] = doc.get("_id", "")
        event["_index"] = doc.get("_index", "")
        return event

    def _search(self, body):
        url = f"{self.host}/{self.index}/_search"
        data = json.dumps(body).encode()
        req = urllib.request.Request(
            url, data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            log.error(f"Erro HTTP OpenSearch: {e.code} {e.reason}")
            return None
        except Exception as e:
            log.error(f"Erro conectando ao OpenSearch: {e}")
            return None

    def poll_events(self):
        body = {
            "size": self.max_docs,
            "sort": [{"@timestamp": "asc"}],
            "query": {
                "bool": {
                    "must_not": [{"exists": {"field": "soc_processed"}}],
                }
            },
        }

        if self.bookmark.get("last_timestamp"):
            body["query"]["bool"]["must"] = [
                {"range": {"@timestamp": {"gt": self.bookmark["last_timestamp"]}}}
            ]

        result = self._search(body)
        if not result:
            return

        hits = result.get("hits", {}).get("hits", [])
        if not hits:
            return

        last_ts = None
        last_id = None
        count = 0

        for hit in hits:
            doc = self._map_ecs(hit)
            if doc:
                yield doc
                count += 1
            last_ts = hit.get("_source", {}).get("@timestamp") or last_ts
            last_id = hit.get("_id") or last_id

        if last_ts:
            self.bookmark["last_timestamp"] = last_ts
            self.bookmark["last_id"] = last_id
            self._save_bookmark(last_ts, last_id)
            log.info(f"Bookmark atualizado: {last_ts} ({count} eventos)")

    def run_forever(self, callback):
        log.info(f"OpenSearchReader iniciado: {self.host}/{self.index}")
        while True:
            try:
                for event in self.poll_events():
                    try:
                        callback(event)
                    except Exception as e:
                        log.error(f"Erro no callback: {e}")
            except Exception as e:
                log.error(f"Erro no poll: {e}")

            time.sleep(self.poll_interval)

    def health(self):
        url = f"{self.host}/_cluster/health"
        try:
            resp = urllib.request.urlopen(url, timeout=5)
            data = json.loads(resp.read())
            return {
                "status": data.get("status"),
                "nodes": data.get("number_of_nodes"),
                "active_shards": data.get("active_shards"),
            }
        except Exception as e:
            return {"error": str(e)}
