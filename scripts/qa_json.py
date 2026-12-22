#!/usr/bin/env python3
"""QA JSON: parseo de todos los JSON del repo + consistencia de copias del catálogo."""
import os, json, hashlib

ROOT = "C:/Users/julii/hubie"
SKIP = {"node_modules", ".git", "__pycache__", ".pytest_cache"}

def walk():
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for fn in fs:
            if fn.endswith(".json"):
                yield os.path.join(base, fn)

bad, ok = [], 0
for p in sorted(walk()):
    try:
        with open(p, encoding="utf-8") as fh:
            json.load(fh)
        ok += 1
    except Exception as e:
        bad.append((os.path.relpath(p, ROOT), str(e)))

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

copias = {
    "assets/catalog.json": "worker/public/assets/catalog.json",
}
diffs = []
for a, b in copias.items():
    pa, pb = os.path.join(ROOT, a), os.path.join(ROOT, b)
    if not (os.path.exists(pa) and os.path.exists(pb)):
        diffs.append(f"falta copia: {b}")
    elif sha(pa) != sha(pb):
        diffs.append(f"catálogos distintos: {a} != {b}")

out = {"json_validos": ok, "json_invalidos": len(bad), "detalle_invalidos": bad,
       "copias_catalogo": "ok" if not diffs else diffs, "ok": not bad and not diffs}
print(json.dumps(out, ensure_ascii=False, indent=2))
