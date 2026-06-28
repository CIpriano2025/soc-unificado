import datetime
import json
import logging
import os
import threading
import time
import uuid

import yaml

log = logging.getLogger("correlation")


class Correlator:
    def __init__(self, rules_dir=None, db_path=None):
        self.rules_dir = rules_dir or os.path.join(os.path.dirname(__file__), "rules")
        self.mu = threading.Lock()
        self.rules = []
        self.windows = {}
        self.db_path = db_path
        self._load_rules()
        if self.db_path:
            self._load_state()

    def _load_rules(self):
        if not os.path.isdir(self.rules_dir):
            return
        self.rules = []
        for fname in sorted(os.listdir(self.rules_dir)):
            if not fname.endswith((".yml", ".yaml")):
                continue
            path = os.path.join(self.rules_dir, fname)
            try:
                with open(path) as f:
                    data = yaml.safe_load(f)
                if not data or "name" not in data:
                    continue
                self.rules.append(data)
                log.info(f"Regra correlacao carregada: {data['name']}")
            except Exception as e:
                log.error(f"Erro carregando regra correlacao {path}: {e}")

    def _load_state(self):
        try:
            with open(self.db_path) as f:
                data = json.load(f)
            self.windows = data.get("windows", {})
            log.info(f"Estado de correlacao restaurado: {len(self.windows)} janelas")
        except (FileNotFoundError, json.JSONDecodeError):
            self.windows = {}

    def _save_state(self):
        if not self.db_path:
            return
        try:
            with open(self.db_path, "w") as f:
                json.dump({"windows": self.windows}, f)
        except Exception as e:
            log.error(f"Erro salvando estado de correlacao: {e}")

    def feed(self, alert):
        results = []
        now = time.time()

        with self.mu:
            for rule in self.rules:
                source = rule.get("source_rule", "")
                if source and alert.get("rule_name") != source:
                    continue

                group_by = rule.get("group_by", "ip")
                key = alert.get("host", {}).get(group_by, "unknown")
                window = rule.get("window", 300)
                threshold = rule.get("threshold", 5)

                window_key = f"{rule['name']}:{key}"
                if window_key not in self.windows:
                    self.windows[window_key] = []

                self.windows[window_key].append(now)
                self.windows[window_key] = [t for t in self.windows[window_key] if now - t < window]

                if len(self.windows[window_key]) >= threshold:
                    correlation = {
                        "alert_id": uuid.uuid4().hex,
                        "timestamp": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "rule_name": rule["name"],
                        "severity": rule.get("severity", "medium"),
                        "source": "correlation",
                        "iocs": [key],
                        "host": alert.get("host", {}),
                        "status": "new",
                    }
                    results.append(correlation)
                    self.windows[window_key] = []

            self._save_state()

        return results
