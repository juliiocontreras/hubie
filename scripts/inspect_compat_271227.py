#!/usr/bin/env python3
"""Inspecciona casos de compatibilidad marcados por QA."""
import json
import os

ROOT = "C:/Users/julii/hubie"
DAY = "data/backup/2026-12-27"


def load(n):
    with open(os.path.join(ROOT, DAY, n), encoding="utf-8-sig") as fh:
        return json.load(fh)


suites = load("suites.json")
tools = load("tools.json")
extras = load("tools_extras.json")
all_tools = {t["id"]: t for t in tools + extras if isinstance(t, dict) and t.get("id")}

for s in suites:
    for t in s.get("tools") or []:
        tool = all_tools.get(t)
        if not tool:
            continue
        comp = tool.get("compatibilidad") or []
        if s["id"] not in comp:
            print(f"{s['id']} {s['nombre']} -> {t} {tool['nombre']} | nivel={tool.get('nivel')} grupo={tool.get('grupo')} | compat={comp[:8]}{'...' if len(comp) > 8 else ''}")

print("\n--- tool C003/C004/C005/C009 ---")
for tid in ("C003", "C004", "C005", "C009"):
    print(tid, json.dumps(all_tools.get(tid), ensure_ascii=False)[:600])
print("\n--- suites S002/S006/S007/S008/S014 tools ---")
for s in suites:
    if s["id"] in ("S002", "S006", "S007", "S008", "S014"):
        print(s["id"], s["nombre"], s.get("tools"))