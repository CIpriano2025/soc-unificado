import os

import yaml

from detection.sigma_parser import SigmaRule


class Rule:
    def __init__(self, name, severity, conditions, source="sigma"):
        self.name = name
        self.severity = severity
        self.conditions = conditions
        self.source = source

    def match(self, event):
        for cond in self.conditions:
            field = cond.get("field", "")
            operator = cond.get("op", "contains")
            value = cond.get("value", "")

            event_value = event.get(field, "")
            if isinstance(event_value, str):
                event_value = event_value.lower()
            elif event_value is None:
                event_value = ""

            if operator == "contains":
                if value.lower() not in str(event_value):
                    return False
            elif operator == "eq":
                if str(event_value) != value.lower():
                    return False
            elif operator == "re":
                import re
                if not re.search(value, str(event_value), re.IGNORECASE):
                    return False
            elif operator == "ne":
                if str(event_value) == value.lower():
                    return False

        return True


class RulesLoader:
    def __init__(self, rules_dir):
        self.rules_dir = rules_dir
        self.rules = []

    def load_all(self):
        if not os.path.isdir(self.rules_dir):
            return []
        self.rules = []
        seen = set()
        for fname in sorted(os.listdir(self.rules_dir)):
            if not fname.endswith((".yml", ".yaml")):
                continue
            path = os.path.join(self.rules_dir, fname)
            rule = self._load_file(path)
            if rule:
                if rule.name in seen:
                    continue
                seen.add(rule.name)
                self.rules.append(rule)
        return self.rules

    def _load_file(self, path):
        try:
            with open(path) as f:
                data = yaml.safe_load(f)
            if not data:
                return None

            if "detection" in data:
                return SigmaRule(data)

            if "name" not in data:
                return None
            return Rule(
                name=data["name"],
                severity=data.get("severity", "low"),
                conditions=data.get("conditions", []),
                source=data.get("source", "sigma"),
            )
        except Exception as e:
            import datetime
            import sys
            print(
                '{"timestamp":"%s","level":"ERROR","module":"rules_loader",'
                '"message":"Erro carregando regra %s: %s"}'
                % (datetime.datetime.now().isoformat(), path, e),
                file=sys.stderr,
            )
            return None
