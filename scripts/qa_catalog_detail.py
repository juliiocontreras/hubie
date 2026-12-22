#!/usr/bin/env python3
"""Detalle del catálogo vivo: suites, herramientas y correspondencias."""
import json, os

ROOT = "C:/Users/julii/hubie"
cat = json.load(open(os.path.join(ROOT, "assets", "catalog.json"), encoding="utf-8"))

print("SUITES", len(cat["suites"]))
for s in cat["suites"]:
    print(" ", s.get("id"), "|", s.get("name"), "| precio", s.get("price"), "| users", s.get("users"),
          "| keys", [k for k in s if k not in ("id", "name", "price", "users")])

print("\nTOOLS", len(cat["tools"]))
for t in cat["tools"][:12]:
    print(" ", t.get("id"), "|", t.get("name"), "| group", t.get("group"), "| price", t.get("price"),
          "| included", t.get("included"), "| suiteId", t.get("suiteId"), "| keys", len(t))
print("  ...")
for t in cat["tools"][-6:]:
    print(" ", t.get("id"), "|", t.get("name"), "| suiteId", t.get("suiteId"))

print("\nEXTRAS", len(cat["extras"]))
for e in cat["extras"]:
    print(" ", e.get("id"), "|", e.get("name"), "| keys", list(e)[:8])

# herramientas por suite
from collections import Counter
c = Counter(t.get("suiteId") for t in cat["tools"] if t.get("suiteId"))
print("\nherramientas por suite:", dict(sorted(c.items(), key=lambda x: str(x[0]))))
print("tools sin suiteId:", [t.get("id") for t in cat["tools"] if not t.get("suiteId")])

# legados: cuántos herramientas no están en catálogo
LEG = os.path.join(ROOT, "data", "backup", "legados")
def rows(d):
    if isinstance(d, list): return d
    if isinstance(d, dict):
        for k in ("items", "data", "entries", "records"):
            if isinstance(d.get(k), list): return d[k]
    return []
leg = set()
for n in ("tools.json", "tools_extras.json"):
    leg |= {r.get("id") for r in rows(json.load(open(os.path.join(LEG, n), encoding="utf-8"))) if r.get("id")}
cat_ids = {t.get("id") for t in cat["tools"]} | {e.get("id") for e in cat["extras"]}
print("\nherramientas legados sin catálogo:", len(leg - cat_ids), sorted(leg - cat_ids)[:40])
print("catálogo sin legado:", len(cat_ids - leg), sorted(cat_ids - leg)[:20])