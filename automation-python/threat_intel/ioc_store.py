import ipaddress
import threading
import time


class IOCEntry:
    __slots__ = ("value", "type", "source", "tlp", "first_seen", "last_seen", "tags")

    def __init__(self, value, ioc_type, source="misp", tlp="white",
                 tags=None):
        self.value = value
        self.type = ioc_type
        self.source = source
        self.tlp = tlp
        self.first_seen = time.time()
        self.last_seen = time.time()
        self.tags = tags or []


class IOCStore:
    def __init__(self, max_size=10000, default_ttl=3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._lock = threading.Lock()
        self._iocs = {}
        self._access_order = []

    def add(self, value, ioc_type, source="misp", tlp="white", tags=None):
        with self._lock:
            key = self._normalize(value)
            if key in self._iocs:
                self._iocs[key].last_seen = time.time()
                self._access_order.remove(key)
                self._access_order.append(key)
                return
            if len(self._iocs) >= self.max_size:
                oldest = self._access_order.pop(0)
                del self._iocs[oldest]
            self._iocs[key] = IOCEntry(value, ioc_type, source, tlp, tags)
            self._access_order.append(key)

    def add_batch(self, iocs):
        for ioc in iocs:
            self.add(**ioc)

    def remove_expired(self):
        now = time.time()
        with self._lock:
            expired = [k for k, v in self._iocs.items()
                       if now - v.last_seen > self.default_ttl]
            for k in expired:
                del self._iocs[k]
                self._access_order.remove(k)
            return len(expired)

    def match(self, field_value):
        if not field_value:
            return None
        nv = self._normalize(field_value)
        with self._lock:
            exact = self._iocs.get(nv)
            if exact:
                return exact
            is_text = len(field_value.split()) > 1
            for key, entry in self._iocs.items():
                if entry.type in ("ip-src", "ip-dst"):
                    if self._ip_match(field_value, entry.value):
                        return entry
                    if is_text and entry.value in field_value:
                        return entry
                elif entry.type == "domain":
                    if self._domain_match(nv, entry.value):
                        return entry
                    if is_text and entry.value.lower() in nv:
                        return entry
                elif entry.type == "url":
                    if entry.value in field_value:
                        return entry
                elif entry.type in ("md5", "sha1", "sha256"):
                    if nv == entry.value.lower():
                        return entry
            return None

    def match_event(self, event):
        results = []
        if isinstance(event, dict):
            for field in ("msg", "exe", "user", "ip", "hostname"):
                val = event.get(field, "")
                if isinstance(val, str):
                    m = self.match(val)
                    if m:
                        results.append(m)
        else:
            for attr in ("Msg", "Exe", "User", "IP", "Hostname"):
                val = getattr(event, attr, "")
                if isinstance(val, str):
                    m = self.match(val)
                    if m:
                        results.append(m)
        return results

    def count(self):
        with self._lock:
            return len(self._iocs)

    def clear(self):
        with self._lock:
            self._iocs.clear()
            self._access_order.clear()

    @staticmethod
    def _normalize(value):
        v = value.strip().lower()
        return v

    @staticmethod
    def _ip_match(value, ioc_ip):
        try:
            addr = ipaddress.ip_address(value.strip())
            net = ipaddress.ip_network(ioc_ip, strict=False)
            return addr in net
        except ValueError:
            return False

    @staticmethod
    def _domain_match(value, ioc_domain):
        v = value.lower()
        d = ioc_domain.lower()
        if v == d:
            return True
        if v.endswith("." + d):
            return True
        return False
