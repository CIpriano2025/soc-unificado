import json
import uuid
from datetime import UTC, datetime


class Host:
    def __init__(self, id="", ip="", hostname=""):
        self.id = id
        self.ip = ip
        self.hostname = hostname

    def to_dict(self):
        return {"id": self.id, "ip": self.ip, "hostname": self.hostname}


class Alert:
    def __init__(self, rule_name, severity, source, iocs=None, host=None):
        self.alert_id = str(uuid.uuid4())
        self.timestamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.rule_name = rule_name
        self.severity = severity
        self.source = source
        self.iocs = iocs or []
        self.host = host or Host()
        self.status = "new"

    def to_dict(self):
        return {
            "alert_id": self.alert_id,
            "timestamp": self.timestamp,
            "rule_name": self.rule_name,
            "severity": self.severity,
            "source": self.source,
            "iocs": self.iocs,
            "host": self.host.to_dict(),
            "status": self.status,
        }

    def to_json(self):
        return json.dumps(self.to_dict())
