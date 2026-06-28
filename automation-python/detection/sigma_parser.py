import re

_SIGMA_OPERATORS = {
    "contains": lambda f, v: v.lower() in str(f).lower(),
    "startswith": lambda f, v: str(f).lower().startswith(v.lower()),
    "endswith": lambda f, v: str(f).lower().endswith(v.lower()),
    "eq": lambda f, v: str(f).lower() == v.lower(),
    "re": lambda f, v: bool(re.search(v, str(f), re.IGNORECASE)),
    "base64": lambda f, v: v.lower() in _try_b64decode(str(f)),
}

_AGG_MODIFIERS = {"all", "any"}


def _try_b64decode(s):
    try:
        import base64
        return base64.b64decode(s).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _parse_field_expression(key):
    parts = key.split("|")
    field = parts[0]
    modifiers = parts[1:] if len(parts) > 1 else []
    return field, modifiers


def _tokenize_condition(expr):
    tokens = []
    i = 0
    while i < len(expr):
        if expr[i] in "()":
            tokens.append(expr[i])
            i += 1
        elif expr[i].isspace():
            i += 1
        else:
            j = i
            while j < len(expr) and expr[j] not in "() \t\n\r":
                j += 1
            tokens.append(expr[i:j])
            i = j
    return tokens


def _parse_condition_tokens(tokens, pos=0):
    if pos >= len(tokens):
        return None, pos

    token = tokens[pos]

    if token == "(":
        node, pos = _parse_or_expr(tokens, pos + 1)
        if pos < len(tokens) and tokens[pos] == ")":
            pos += 1
        return node, pos

    elif token == "not":
        child, pos = _parse_condition_tokens(tokens, pos + 1)
        return {"type": "not", "child": child}, pos

    elif token == "all" and pos + 2 < len(tokens) and tokens[pos + 1] == "of":
        pattern = tokens[pos + 2]
        pos += 3
        return {"type": "all_of", "pattern": pattern}, pos

    elif token == "1" and pos + 2 < len(tokens) and tokens[pos + 1] == "of":
        pattern = tokens[pos + 2]
        pos += 3
        return {"type": "one_of", "pattern": pattern}, pos

    else:
        return {"type": "selection", "name": token}, pos + 1


def _parse_or_expr(tokens, pos=0):
    left, pos = _parse_and_expr(tokens, pos)
    while pos < len(tokens) and tokens[pos] == "or":
        _, pos = pos + 1, pos + 1
        right, pos = _parse_and_expr(tokens, pos)
        left = {"type": "or", "children": [left, right]}
    return left, pos


def _parse_and_expr(tokens, pos=0):
    left, pos = _parse_condition_tokens(tokens, pos)
    while pos < len(tokens) and tokens[pos] == "and":
        _, pos = pos + 1, pos + 1
        right, pos = _parse_condition_tokens(tokens, pos)
        left = {"type": "and", "children": [left, right]}
    return left, pos


def _compile_condition(expr):
    if not expr:
        return {"type": "true"}
    tokens = _tokenize_condition(expr)
    ast, _ = _parse_or_expr(tokens, 0)
    return ast


class SigmaRule:
    def __init__(self, raw):
        self.raw = raw
        self.title = raw.get("title", "untitled")
        self.rule_id = raw.get("id", "")
        self.status = raw.get("status", "test")
        self.description = raw.get("description", "")
        self.author = raw.get("author", "")
        self.logsource = raw.get("logsource", {})
        self.tags = raw.get("tags", [])
        self.level = raw.get("level", "low")
        self.falsepositives = raw.get("falsepositives", [])
        self.reference = raw.get("reference", "")

        detection = raw.get("detection", {})
        self.selections = {}
        self.condition_expr = ""
        for key, val in detection.items():
            if key == "condition":
                self.condition_expr = val
            elif key == "timeframe":
                continue
            elif isinstance(val, dict):
                self.selections[key] = val
        self.condition_ast = _compile_condition(self.condition_expr)

        self._mitre_tactics = []
        self._mitre_techniques = []
        for tag in self.tags:
            if tag.startswith("attack."):
                parts = tag.split(".")
                if len(parts) == 2:
                    self._mitre_tactics.append(parts[1])
                elif len(parts) >= 3:
                    self._mitre_techniques.append(parts[2])

    @property
    def name(self):
        s = self.title.lower().replace(" ", "_").replace("/", "_")
        s = re.sub(r"[^a-z0-9_]", "", s)
        return s[:80] or "sigma_rule"

    @property
    def severity(self):
        return self._map_level(self.level)

    @staticmethod
    def _map_level(level):
        return {"informational": "low", "low": "low",
                "medium": "medium", "high": "high",
                "critical": "critical"}.get(level, "low")

    @property
    def mitre_attack(self):
        return {"tactics": self._mitre_tactics, "techniques": self._mitre_techniques}

    def match(self, event):
        if self.condition_ast is None:
            return False
        return self._eval_node(self.condition_ast, event)

    def _eval_node(self, node, event):
        t = node["type"]
        if t == "true":
            return True
        elif t == "selection":
            return self._eval_selection(node["name"], event)
        elif t == "and":
            return all(self._eval_node(c, event) for c in node.get("children", []))
        elif t == "or":
            return any(self._eval_node(c, event) for c in node.get("children", []))
        elif t == "not":
            child = node.get("child")
            return not self._eval_node(child, event) if child else True
        elif t == "all_of":
            return self._eval_all_of(node["pattern"], event)
        elif t == "one_of":
            return self._eval_one_of(node["pattern"], event)
        return False

    def _eval_selection(self, name, event):
        sel = self.selections.get(name)
        if not sel or not isinstance(sel, dict):
            return False
        for key, value in sel.items():
            field, modifiers = _parse_field_expression(key)
            event_val = self._resolve_field(event, field)
            if event_val is None:
                return False

            if not isinstance(value, list):
                value = [value]

            if not modifiers:
                modifiers = ["eq"]

            if not self._match_values(event_val, value, modifiers):
                return False
        return True

    def _resolve_field(self, event, field):
        parts = field.split(".")
        val = event
        for p in parts:
            if isinstance(val, dict):
                val = val.get(p)
            else:
                return None
        return val

    def _match_values(self, event_val, patterns, modifiers):
        if not isinstance(event_val, list):
            event_val = [event_val]

        last_op = "eq"
        for m in reversed(modifiers):
            if m not in _AGG_MODIFIERS:
                last_op = m
                break
        op_func = _SIGMA_OPERATORS.get(last_op, _SIGMA_OPERATORS["eq"])
        agg = "all" if "all" in modifiers else "any"

        for ev in event_val:
            if ev is None:
                continue
            ev_str = str(ev)
            if agg == "all":
                if not all(op_func(ev_str, p) for p in patterns):
                    return False
            else:
                if any(op_func(ev_str, p) for p in patterns):
                    continue
                return False
        return True

    def _eval_all_of(self, pattern, event):
        if pattern == "them":
            target_names = list(self.selections.keys())
        else:
            pattern_re = self._glob_to_re(pattern)
            target_names = [n for n in self.selections if pattern_re.match(n)]
        if not target_names:
            return False
        return all(self._eval_selection(n, event) for n in target_names)

    def _eval_one_of(self, pattern, event):
        if pattern == "them":
            target_names = list(self.selections.keys())
        else:
            pattern_re = self._glob_to_re(pattern)
            target_names = [n for n in self.selections if pattern_re.match(n)]
        return any(self._eval_selection(n, event) for n in target_names)

    @staticmethod
    def _glob_to_re(pattern):
        parts = pattern.split("*")
        re_parts = [re.escape(p) for p in parts]
        return re.compile("^" + ".*".join(re_parts) + "$")

    def to_internal_dict(self):
        return {
            "name": self.name,
            "severity": self.severity,
            "source": "sigma",
            "sigma_id": self.rule_id,
            "title": self.title,
            "description": self.description,
            "tags": self.tags,
            "mitre_attack": self.mitre_attack,
            "logsource": self.logsource,
            "status": self.status,
        }

