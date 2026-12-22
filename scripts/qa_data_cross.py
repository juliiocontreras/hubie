#!/usr/bin/env python3
"""QA: catálogo vivo vs legados — ids, suites, herramientas."""
import json, os
from collections import Counter

ROOT = "C:/Users/julii/hubie"
LEG = os.path.join(ROOT, "data", "backup", "legados")

def rows(d):
    if isinstance(d, list): return d
    if isinstance(d, dict):
        for k in ("items", "data", "entries", "records", "suites", "tools"):
            if isinstance(d.get(k), list): return d[k]
    return []

def ids(rs): return {r.get("id") for r in rs if isinstance(r, dict) and r.get("id")}

cat = json.load(open(os.path.join(ROOT, "assets", "catalog.json"), encoding="utf-8"))
print("catalog version", cat.get("version"), "complete", cat.get("complete"), "source", cat.get("source"))
print("suites:", [s.get("id") for s in cat.get("suites", [])])
print("tools:", len(cat.get("tools", [])), sorted(ids(cat.get("tools", [])))[:60])
print("extras:", len(cat.get("extras", [])), sorted(ids(cat.get("extras", []))))
print("rules:", json.dumps(cat.get("rules"), ensure_ascii=False)[:400])

for n in ["suites.json", "tools.json", "tools_extras.json"]:
    d = json.load(open(os.path.join(LEG, n), encoding="utf-8"))
    print("\n", n, "items:", len(d))
    print(" ids:", sorted(ids(d))[:80])

# cruce
tools = rows(json.load(open(os.path.join(LEG, "tools.json"), encoding="utf-8")))
tools_x = rows(json.load(open(os.path.join(LEG, "tools_extras.json"), encoding="utf-8")))
all_tool_ids = ids(tools) | ids(tools_x)
print("\ntool ids total legados:", len(all_tool_ids))
suites = rows(json.load(open(os.path.join(LEG, "suites.json"), encoding="utf-8")))
refs = []
for s in suites:
    if not isinstance(s, dict): continue
    for t in (s.get("tools") or []):
        if isinstance(t, dict): t = t.get("id")
        if t and t not in all_tool_ids:
            refs.append((s.get("id"), t))
print("refs sin solución en tools.json+tools_extras.json:", refs[:20], len(refs))
# qué archivo resuelve cada ref
print("refs solo en tools_extras:", len([r for r in refs if r[1] in ids(tools_x)]))
print("refs solo en tools.json:", len([r for r in refs if r[1] in ids(tools)]))
# suites del catálogo vs legados
print("\nsuites catalog", len(cat.get("suites", [])), "legados", len(suites))
print("legados no en catálogo:", sorted(ids(suites) - ids(cat.get("suites", []))))
print("catálogo no en legados:", sorted(ids(cat.get("suites", [])) - ids(suites)))