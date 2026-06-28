import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request

log = logging.getLogger("lokireader")


class LokiReader:
    def __init__(self, host="http://localhost:3100", query='{agent="soc-agent-2.0"}',
                 bookmark_path=None, poll_interval=5, max_docs=500):
        self.host = host.rstrip("/")
        self.query = query
        self.bookmark_path = bookmark_path or os.path.join(
            os.path.dirname(__file__), "..", "data", "loki_bookmark.json"
        )
        self.poll_interval = poll_interval
        self.max_docs = max_docs
        self.bookmark = self._load_bookmark()

    def _load_bookmark(self):
        try:
            with open(self.bookmark_path) as f:
                data = json.load(f)
                log.info(f"Bookmark carregado: {data.get('last_ns')}")
                return data
        except (FileNotFoundError, json.JSONDecodeError):
            log.info("Bookmark nao encontrado — iniciando do comeco")
            return {"last_ns": None}

    def _save_bookmark(self, ns):
        try:
            os.makedirs(os.path.dirname(self.bookmark_path), exist_ok=True)
            with open(self.bookmark_path, "w") as f:
                json.dump({"last_ns": ns}, f)
        except Exception as e:
            log.error(f"Erro salvando bookmark: {e}")

    def _query(self, start_ns):
        params = {
            "query": self.query,
            "direction": "forward",
            "limit": str(self.max_docs),
        }
        if start_ns:
            params["start"] = str(start_ns)
        else:
            params["start"] = str(int(time.time() * 1e9) - 3600_000_000_000)

        url = f"{self.host}/loki/api/v1/query_range?{urllib.parse.urlencode(params)}"

        try:
            req = urllib.request.Request(url, method="GET")
            resp = urllib.request.urlopen(req, timeout=10)
            return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            log.error(f"Erro HTTP Loki: {e.code} {e.reason}")
            return None
        except Exception as e:
            log.error(f"Erro conectando ao Loki: {e}")
            return None

    def poll_events(self):
        result = self._query(self.bookmark.get("last_ns"))
        if not result or result.get("status") != "success":
            return

        streams = result.get("data", {}).get("result", [])
        if not streams:
            return

        last_ns = self.bookmark.get("last_ns")
        count = 0

        for stream in streams:
            for ts_ns, line in stream.get("values", []):
                if last_ns and ts_ns <= last_ns:
                    continue
                try:
                    event = json.loads(line)
                    event["_ts_ns"] = ts_ns
                    yield event
                    count += 1
                except json.JSONDecodeError:
                    continue

                if last_ns is None or ts_ns > last_ns:
                    last_ns = ts_ns

        if last_ns:
            self.bookmark["last_ns"] = last_ns
            self._save_bookmark(last_ns)
            log.info(f"Bookmark Loki atualizado: {last_ns} ({count} eventos)")

    def run_forever(self, callback):
        log.info(f"LokiReader iniciado: {self.host} query={self.query}")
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
        url = f"{self.host}/ready"
        try:
            resp = urllib.request.urlopen(url, timeout=5)
            return {"status": "ok" if resp.status == 200 else "degraded"}
        except Exception as e:
            return {"error": str(e)}
