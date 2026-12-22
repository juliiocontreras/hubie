#!/usr/bin/env python3
"""Inspecciona estructura del catálogo y legados + referencias herramienta<->suite."""
import json, os

ROOT = "C:/Users/julii/hubie"
LEG = os.path.join(ROOT, "data", "backup", "legados")

def show(p, maxlen=1200):
    d = json.load(open(p, encoding="utf-8"))
    print("=====", os.path.relpath(p, ROOT), type(d).__name__)
    if isinstance(d, list):
        print("items:", len(d))
        if d: print("primero:", json.dumps(d[0], ensure_ascii=False)[:maxlen])
    else:
        print("claves:", list(d.keys())[:20])
        for k in list(d.keys())[:6]:
            v = d[k]
            print(" ", k, "->", (type(v).__name__, len(v) if hasattr(v, "__len__") else v),
                  json.dumps(v[0], ensure_ascii=False)[:300] if isinstance(v, list) and v else "")

show(os.path.join(ROOT, "assets", "catalog.json"))

print("\n--- legados ---")
for n in ["suites.json", "tools.json", "tools_extras.json"]:
    show(os.path.join(LEG, n))

# referencias: suites -> tools
def rows(d):
    if isinstance(d, list): return d
    if isinstance(d, dict):
        for k in ("items", "data", "entries", "records", "suites", "tools"):
            if isinstance(d.get(k), list): return d[k]
    return []

print("\n--- coherencia suites.json -> tools.json ---")
suites = rows(json.load(open(os.path.join(LEG, "suites.json"), encoding="utf-8")))
tools = rows(json.load(open(os.path.join(LEG, "tools.json"), encoding="utf-8")))
tool_ids = {t.get("id") for t in tools if isinstance(t, dict) and t.get("id")}
print("suites:", len(suites), "tools:", len(tools))
refs = []
for s in suites:
    if not isinstance(s, dict): continue
    sid = s.get("id")
    ts = s.get("tools") or s.get("toolIds") or []
    if isinstance(ts, str): ts = [x.strip() for x in ts.split(",") if x.strip()]
    for t in ts:
        if isinstance(t, dict): t = t.get("id")
        if t and t not in tool_ids:
            refs.append((sid, t))
print("refs a herramientas inexistentes:", refs[:20], "total", len(refs))

print("\n--- coherencia catálogo ---")
cat = json.load(open(os.path.join(ROOT, "assets", "catalog.json"), encoding="utf-8"))
cs = {s.get("id") for s in cat.get("suites", []) if s.get("id")}
ct = {t.get("id") for t in cat.get("tools", []) if t.get("id")}
print("catalog suites:", len(cs), "tools:", len(ct))
print("tool.suiteId huérfano:", sorted({t.get("suiteId") for t in cat.get("tools", []) if t.get("suiteId") and t.get("suiteId") not in cs}))
print("campos muestra tool:", json.dumps(cat.get("tools", [{}])[0], ensure_ascii=False)[:500])