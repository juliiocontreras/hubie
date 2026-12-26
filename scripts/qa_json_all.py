#!/usr/bin/env python3
"""Valida TODOS los JSON de data/backup (recursivo) y los catálogos del worker."""
import json, os, sys
from datetime import datetime

ROOT = "C:/Users/julii/hubie"
REPORT = os.path.join(ROOT, "data", "backup", "qa_json_all.json")
problemas, info = [], {}

for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "data", "backup")):
    dirnames[:] = [d for d in dirnames if d != "__pycache__"]
    for f in sorted(filenames):
        if not f.endswith(".json"):
            continue
        p = os.path.join(dirpath, f)
        rel = os.path.relpath(p, ROOT)
        try:
            with open(p, encoding="utf-8") as fh:
                json.load(fh)
            info[rel] = "ok"
        except Exception as e:
            problemas.append("JSON invalido %s: %s" % (rel, e))

for f in ["assets/catalog.json", "worker/public/assets/catalog.json"]:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as fh:
                json.load(fh)
            info[f] = "ok"
        except Exception as e:
            problemas.append("JSON invalido %s: %s" % (f, e))
    else:
        problemas.append("falta %s" % f)

out = {"fecha": datetime.now().strftime("%Y-%m-%d"), "json_validos": len(info), "problemas": problemas,
       "ok": not problemas}
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False, indent=2))