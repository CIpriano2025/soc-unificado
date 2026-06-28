"""Convert Sigma .yaml rules to rules_loader custom format."""
import os
import sys

import yaml

RULES_DIR = sys.argv[1] if len(sys.argv) > 1 else "detection/rules"
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else RULES_DIR

for fname in sorted(os.listdir(RULES_DIR)):
    if not fname.endswith(".yaml"):
        continue
    path = os.path.join(RULES_DIR, fname)
    with open(path) as f:
        data = yaml.safe_load(f)
    if not data or "title" not in data:
        continue

    selection = data.get("detection", {}).get("selection", {})
    conditions = []
    for field_expr, value in selection.items():
        if "|" in field_expr:
            field, op = field_expr.split("|", 1)
        else:
            field, op = field_expr, "contains"
        if op == "re":
            op = "re"
        elif op == "contains":
            op = "contains"
        elif op == "eq":
            op = "eq"
        elif "|" in field_expr and "all" in field_expr.split("|"):
            continue
        if isinstance(value, list):
            value = " ".join(str(v) for v in value)
        conditions.append({"field": field, "op": op, "value": str(value)})

    if not conditions:
        continue

    out = {
        "name": data["title"].lower().replace(" ", "_"),
        "severity": data.get("level", "low"),
        "source": data.get("source", "sigma"),
        "conditions": conditions,
    }

    out_name = fname.replace(".yaml", ".yml")
    out_path = os.path.join(OUT_DIR, out_name)
    with open(out_path, "w") as f:
        yaml.dump(out, f, default_flow_style=False, allow_unicode=True)
    print(f"  + {out_name} ({len(conditions)} conditions)")

print(f"\nConverted {len([f for f in os.listdir(RULES_DIR) if f.endswith('.yaml')])} rules")
