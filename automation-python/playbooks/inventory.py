import os

import yaml


class HostEntry:
    def __init__(self, name, data):
        self.name = name
        self.ip = data.get("ip", "")
        self.os = data.get("os", "linux")
        self.user = data.get("user", "root")
        self.port = data.get("port", 22)
        self.key_file = data.get("key_file", "")

    def __repr__(self):
        return f"{self.name}({self.ip}, {self.os})"


class Inventory:
    def __init__(self, path=None):
        if path is None:
            path = os.path.join(os.path.dirname(__file__), "hosts.yml")
        self.path = path
        self.hosts = {}
        self._load()

    def _load(self):
        if not os.path.isfile(self.path):
            return
        with open(self.path) as f:
            data = yaml.safe_load(f)
        if not data:
            return
        for group, hosts in data.items():
            if not isinstance(hosts, dict):
                continue
            for name, conf in hosts.items():
                self.hosts[name] = HostEntry(name, conf)

    def by_os(self, os_name):
        return [h for h in self.hosts.values() if h.os == os_name]

    def get(self, name):
        return self.hosts.get(name)
