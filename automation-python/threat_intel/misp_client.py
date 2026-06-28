import json
import logging
import urllib.error
import urllib.request

log = logging.getLogger("misp_client")

MISP_ATTRIBUTE_TYPES = {
    "ip-dst": "ip-dst",
    "ip-src": "ip-src",
    "domain": "domain",
    "hostname": "domain",
    "url": "url",
    "uri": "url",
    "md5": "md5",
    "sha1": "sha1",
    "sha256": "sha256",
    "email": "email",
    "filename": "filename",
    "regkey": "registry",
    "mutex": "mutex",
}


class MISPClient:
    def __init__(self, feed_url=None, api_url=None, api_key=None,
                 timeout=30, verify_ssl=True):
        self.feed_url = feed_url
        self.api_url = api_url
        self.api_key = api_key
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self._last_etag = None

    def fetch_feed(self):
        if self.feed_url:
            return self._fetch_feed_url()
        if self.api_url:
            return self._fetch_api()
        return []

    def _fetch_feed_url(self):
        try:
            req = urllib.request.Request(self.feed_url)
            if self._last_etag:
                req.add_header("If-None-Match", self._last_etag)
            if not self.verify_ssl:
                import ssl
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                resp = urllib.request.urlopen(req, timeout=self.timeout, context=ctx)
            else:
                resp = urllib.request.urlopen(req, timeout=self.timeout)
            if resp.status == 304:
                return None
            etag = resp.headers.get("ETag")
            if etag:
                self._last_etag = etag
            data = json.loads(resp.read().decode("utf-8"))
            iocs = self._parse_misp_json(data)
            log.info("Feed %s: %d IOCs", self.feed_url, len(iocs))
            return iocs
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return None
            log.error("HTTP %d fetching feed %s: %s", e.code, self.feed_url, e)
        except Exception as e:
            log.error("Erro fetching feed %s: %s", self.feed_url, e)
        return []

    def _fetch_api(self):
        if not self.api_url:
            return []
        url = self.api_url.rstrip("/") + "/events/index"
        try:
            req = urllib.request.Request(url)
            if self.api_key:
                req.add_header("Authorization", self.api_key)
                req.add_header("Accept", "application/json")
            resp = urllib.request.urlopen(req, timeout=self.timeout)
            data = json.loads(resp.read().decode("utf-8"))
            iocs = self._parse_misp_json(data)
            log.info("API %s: %d IOCs", self.api_url, len(iocs))
            return iocs
        except Exception as e:
            log.error("Erro fetching API %s: %s", self.api_url, e)
        return []

    @staticmethod
    def _parse_misp_json(data):
        iocs = []
        events = data if isinstance(data, list) else [data.get("Event", data)]
        for event in events:
            attrs = event.get("Event", event).get("Attribute", [])
            for attr in attrs:
                if not attr.get("to_ids", True):
                    continue
                value = attr.get("value", "").strip()
                raw_type = attr.get("type", "")
                ioc_type = MISP_ATTRIBUTE_TYPES.get(raw_type)
                if not ioc_type or not value:
                    continue
                tags = []
                for t in attr.get("Tag", []):
                    tag_name = t.get("name", "")
                    if tag_name:
                        tags.append(tag_name)
                iocs.append({
                    "value": value,
                    "ioc_type": ioc_type,
                    "source": "misp",
                    "tlp": _extract_tlp(tags),
                    "tags": tags,
                })
        return iocs


CIRCL_FEED_URL = "https://www.circl.lu/doc/misp/feed-osint/manifest.json"
CIRCL_BASE = "https://www.circl.lu/doc/misp/feed-osint/"


def fetch_circl_feed():
    client = MISPClient(feed_url=CIRCL_FEED_URL)
    return client.fetch_feed()


def _extract_tlp(tags):
    for t in tags:
        t = t.lower()
        if "tlp:red" in t:
            return "red"
        if "tlp:amber" in t:
            return "amber"
        if "tlp:green" in t:
            return "green"
        if "tlp:white" in t:
            return "white"
    return "white"
