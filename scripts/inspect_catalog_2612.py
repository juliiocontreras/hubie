#!/usr/bin/env python3
"""Inspecciona el catálogo vigente y las copias del snapshot (solo lectura)."""
import hashlib
import json
import os

ROOT = "C:/Users/julii/hubie"
CAT = os.path.join(ROOT, "assets", "catalog.json")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


with open(CAT, encoding="utf-8-sig") as fh:
    cat = json.load(fh)

print("version:", cat.get("version"))
print("complete:", cat.get("complete"))
print("claves:", list(cat.keys()))
print("suites:", len(cat.get("suites", [])))
print("tools:", len(cat.get("tools", [])))
print("extras:", len(cat.get("extras", [])))
reglas = cat.get("rules")
print("rules:", len(reglas) if isinstance(reglas, dict) else reglas)
print("sha256:", sha256(CAT))

suites = cat.get("suites", [])
tools = cat.get("tools", [])
extras = cat.get("extras", [])
print("ids suites unicos:", len({s.get("id") for s in suites}) == len(suites))
print("ids tools unicos:", len({t.get("id") for t in tools}) == len(tools))
print("ids extras unicos:", len({e.get("id") for e in extras}) == len(extras))
suite_ids = {s.get("id") for s in suites}
huerfanas = [t.get("id") for t in tools if t.get("suiteId") and t.get("suiteId") not in suite_ids]
print("tools con suite inexistente:", huerfanas or "ninguna")

copias = []
for base, dirs, files in os.walk(os.path.join(ROOT, "data", "backup")):
    dirs[:] = [d for d in dirs if d != "__pycache__"]
    for name in files:
        if name.endswith("_catalog.json") or name == "catalog.json":
            p = os.path.join(base, name)
            if sha256(p) == sha256(CAT):
                copias.append(os.path.relpath(p, ROOT).replace("\\", "/"))
print("copias del catálogo idénticas (SHA):", len(copias))
for c in sorted(copias)[:40]:
    print("  -", c)

# snapshot del día: ¿existe y coincide?
snap = os.path.join(ROOT, "data", "backup", "2026-12-26_catalog.json")
print("snapshot 2026-12-26:", os.path.exists(snap), sha256(snap) == sha256(CAT) if os.path.exists(snap) else "-")
snapdir = os.path.join(ROOT, "data", "backup", "2026-12-26")
print("snapshot dir 2026-12-26:", os.path.isdir(snapdir), len(os.listdir(snapdir)) if os.path.isdir(snapdir) else 0)