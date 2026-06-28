import argparse
import json
import logging
import os
import signal as _signal
import sys
import time
import urllib.request

from correlation.correlator import Correlator
from detection.alert import Alert, Host
from detection.lokireader import LokiReader
from detection.opensearch import OpenSearchReader
from detection.rules_loader import RulesLoader
from threat_intel.collector import start_default_collector
from threat_intel.ioc_store import IOCStore

logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp":"%(asctime)s","level":"%(levelname)s","module":"%(name)s","message":"%(message)s"}',
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
log = logging.getLogger("detection")


class Engine:
    def __init__(self, input_path=None, api_url=None, rules_dir=None,
                 source="file", os_host=None, os_index=None,
                 os_bookmark=None, os_poll=5,
                 loki_host=None, loki_query=None,
                 loki_bookmark=None, loki_poll=5,
                 threat_intel=True):
        self.input_path = input_path or "/dev/stdin"
        self.api_url = api_url or os.getenv("CORE_API_URL", "http://localhost:8090")
        self.rules_dir = rules_dir or os.path.join(
            os.path.dirname(__file__), "rules"
        )
        self.loader = RulesLoader(self.rules_dir)
        self.rules = []
        self.correlator = Correlator()
        self.file_position = 0
        self.file_inode = None
        self.source = source
        self.os_reader = None
        self.loki_reader = None
        self.ti_store = IOCStore()
        self.ti_collector = None
        if threat_intel:
            self.ti_collector = start_default_collector(poll_interval=300)
        if source == "opensearch":
            self.os_reader = OpenSearchReader(
                host=os_host or os.getenv("OS_URL", "http://localhost:9200"),
                index=os_index or os.getenv("OS_INDEX", "logs-generic"),
                bookmark_path=os_bookmark or os.getenv("OS_BOOKMARK"),
                poll_interval=os_poll,
            )
        if source == "loki":
            self.loki_reader = LokiReader(
                host=loki_host or os.getenv("LOKI_URL", "http://localhost:3100"),
                query=loki_query or os.getenv("LOKI_QUERY", '{agent="soc-agent-2.0"}'),
                bookmark_path=loki_bookmark or os.getenv("LOKI_BOOKMARK"),
                poll_interval=loki_poll,
            )

    def reload_rules(self):
        self.rules = self.loader.load_all()
        self.correlator._load_rules()
        log.info(f"Regras recarregadas: {len(self.rules)} deteccao, {len(self.correlator.rules)} correlacao")

    def _handle_sighup(self, signum, frame):
        log.info("SIGHUP recebido — recarregando regras")
        self.reload_rules()

    def run_forever(self):
        log.info(f"Engine iniciada. Regras: {self.rules_dir}")
        self.rules = self.loader.load_all()
        log.info(f"{len(self.rules)} regras carregadas")
        log.info(f"{len(self.correlator.rules)} regras correlacao")

        if len(self.rules) == 0:
            log.warning("Nenhuma regra de deteccao carregada")

        if hasattr(_signal, "SIGHUP"):
            _signal.signal(_signal.SIGHUP, self._handle_sighup)

        if self.source == "opensearch":
            log.info(f"Fonte: OpenSearch ({self.os_reader.host}/{self.os_reader.index})")
            self.os_reader.run_forever(self._process_event)
        elif self.source == "loki":
            log.info(f"Fonte: Loki ({self.loki_reader.host} query={self.loki_reader.query})")
            self.loki_reader.run_forever(self._process_event)
        elif self.input_path == "/dev/stdin":
            self._process_stdin()
        else:
            self._process_file()

    def _process_stdin(self):
        for line in sys.stdin:
            line = line.strip()
            if line:
                event = self._parse_json(line)
                if event:
                    self._process_event(event)

    def _process_file(self):
        while True:
            try:
                if not os.path.isfile(self.input_path):
                    log.warning(f"Aguardando arquivo: {self.input_path}")
                    time.sleep(5)
                    continue

                st = os.stat(self.input_path)
                if self.file_inode is None:
                    self.file_inode = (st.st_dev, st.st_ino)
                if (st.st_dev, st.st_ino) != self.file_inode:
                    log.info("Arquivo rotacionado detectado — resetando posicao")
                    self.file_position = 0
                    self.file_inode = (st.st_dev, st.st_ino)

                if st.st_size < self.file_position:
                    self.file_position = 0

                with open(self.input_path) as f:
                    f.seek(self.file_position)
                    for line in f:
                        line = line.strip()
                        if line:
                            event = self._parse_json(line)
                            if event:
                                self._process_event(event)
                    self.file_position = f.tell()
            except Exception as e:
                log.error(f"Erro lendo arquivo: {e}")

            time.sleep(1)

    def _parse_json(self, line):
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            log.warning(f"JSON invalido ignorado: {line[:100]}")
            return None

    def _process_event(self, event):
        for rule in self.rules:
            try:
                if rule.match(event):
                    self._on_match(rule, event)
            except Exception as e:
                log.error(f"Erro avaliando regra {rule.name}: {e}")
        ioc_matches = self.ti_store.match_event(event)
        if ioc_matches:
            self._on_ioc_match(ioc_matches, event)

    def _on_ioc_match(self, matches, event):
        ioc_values = list({m.value for m in matches})
        host = Host(
            id=event.get("hostname", ""),
            ip=event.get("ip", ""),
            hostname=event.get("hostname", ""),
        )
        alert = Alert(
            rule_name="threat_intel_ioc_match",
            severity="high",
            source="misp",
            iocs=ioc_values,
            host=host,
        )
        log.info(f"ALERTA IOC: {len(matches)} IOCs match - {alert.alert_id}")
        self._send_alert(alert)

    def _on_match(self, rule, event):
        host = Host(
            id=event.get("hostname", ""),
            ip=event.get("ip", ""),
            hostname=event.get("hostname", ""),
        )
        alert = Alert(
            rule_name=rule.name,
            severity=rule.severity,
            source=rule.source,
            iocs=[event.get("ip", "")] if event.get("ip") else [],
            host=host,
        )
        log.info(f"ALERTA: {rule.name} ({rule.severity}) - {alert.alert_id}")
        self._send_alert(alert)

        correlation_alerts = self.correlator.feed(alert.to_dict())
        for ca in correlation_alerts:
            log.info(f"CORRELACAO: {ca['rule_name']} ({ca['severity']}) - {ca['alert_id']}")
            self._send_alert(Alert(
                rule_name=ca["rule_name"],
                severity=ca["severity"],
                source="correlation",
                iocs=ca["iocs"],
                host=Host(
                    id=ca.get("host", {}).get("hostname", ""),
                    ip=ca.get("host", {}).get("ip", ""),
                    hostname=ca.get("host", {}).get("hostname", ""),
                ),
            ))

    def _send_alert(self, alert):
        try:
            api_key = os.getenv("SOC_API_KEY") or os.getenv("API_KEY")
            if not api_key:
                log.error("SOC_API_KEY nao configurada")
                return
            data = alert.to_json().encode()
            req = urllib.request.Request(
                f"{self.api_url}/api/v1/alerts",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                },
                method="POST",
            )
            resp = urllib.request.urlopen(req, timeout=10)
            log.info(f"Alerta enviado: {resp.status}")
        except Exception as e:
            log.error(f"Erro enviando alerta: {e}")


def main():
    parser = argparse.ArgumentParser(description="SOC Detection Engine")
    parser.add_argument("--source", choices=["file", "opensearch", "loki"], default="file",
                        help="Fonte de eventos (default: file)")
    parser.add_argument("--input", help="Arquivo de entrada (default: stdin)")
    parser.add_argument("--rules", help="Diretorio de regras")
    parser.add_argument("--api", help="URL da Core API")
    parser.add_argument("--os-host", help="URL do OpenSearch (default: http://localhost:9200)")
    parser.add_argument("--os-index", help="Indice do OpenSearch (default: logs-generic)")
    parser.add_argument("--os-bookmark", help="Arquivo de bookmark do OpenSearch")
    parser.add_argument("--os-poll", type=int, default=5,
                        help="Intervalo de poll em segundos (default: 5)")
    parser.add_argument("--loki-host", help="URL do Loki (default: http://localhost:3100)")
    parser.add_argument("--loki-query", help="LogQL query (default: {agent=\"soc-agent-2.0\"})")
    parser.add_argument("--loki-bookmark", help="Arquivo de bookmark do Loki")
    parser.add_argument("--loki-poll", type=int, default=5,
                        help="Intervalo de poll em segundos (default: 5)")
    parser.add_argument("--threat-intel", choices=["on", "off"], default="on",
                        help="Threat intelligence feeds (default: on)")
    args = parser.parse_args()

    engine = Engine(
        input_path=args.input,
        api_url=args.api,
        rules_dir=args.rules,
        source=args.source,
        os_host=args.os_host,
        os_index=args.os_index,
        os_bookmark=args.os_bookmark,
        os_poll=args.os_poll,
        loki_host=args.loki_host,
        loki_query=args.loki_query,
        loki_bookmark=args.loki_bookmark,
        loki_poll=args.loki_poll,
        threat_intel=args.threat_intel == "on",
    )
    engine.run_forever()


if __name__ == "__main__":
    main()
