import logging
import threading

from threat_intel.ioc_store import IOCStore
from threat_intel.misp_client import MISPClient

log = logging.getLogger("threat_intel")


class ThreatIntelCollector:
    def __init__(self, store=None, poll_interval=300):
        self.store = store or IOCStore()
        self.poll_interval = poll_interval
        self._stop = threading.Event()
        self._thread = None
        self._clients = []
        self._default_feed = "https://www.circl.lu/doc/misp/feed-osint/manifest.json"

    def add_feed(self, feed_url):
        self._clients.append(MISPClient(feed_url=feed_url))

    def add_api(self, api_url, api_key):
        self._clients.append(MISPClient(api_url=api_url, api_key=api_key))

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        log.info("ThreatIntelCollector iniciado (poll %ds)", self.poll_interval)

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=10)
        log.info("ThreatIntelCollector parado")

    def poll_once(self):
        total = 0
        clients = self._clients[:] if self._clients else [MISPClient(feed_url=self._default_feed)]
        for client in clients:
            iocs = client.fetch_feed()
            if iocs is None:
                continue
            if iocs:
                self.store.add_batch(iocs)
                total += len(iocs)
        expired = self.store.remove_expired()
        count = self.store.count()
        if total > 0 or expired > 0:
            log.info("IOC store: +%d novos, -%d expirados, %d total", total, expired, count)
        return total

    def _run(self):
        while not self._stop.is_set():
            try:
                self.poll_once()
            except Exception as e:
                log.error("Erro no poll: %s", e)
            self._stop.wait(self.poll_interval)


def start_default_collector(poll_interval=300):
    store = IOCStore()
    collector = ThreatIntelCollector(store=store, poll_interval=poll_interval)
    collector.start()
    return store
