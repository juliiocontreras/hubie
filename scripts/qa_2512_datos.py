#!/usr/bin/env python3
"""QA 25/12: datos vivos (data/backup/2026-12-25) vs catálogo, y comprueba que
todos los tools referenciados en suites.json existan en tools.json/tools_extras.json."""
import json, os, sys

ROOT = "C:/Users/julii/hubie"
CUR = os.path.join(ROOT, "data", "backup", "2026-12-25")
LEG = os.path.join(ROOT, "data", "backup", "legados")
CAT = os.path.join(ROOT, "assets", "catalog.json")
bad = []

def rows(d):
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ("items", "data", "entries", "records", "suites", "tools"):
            if isinstance(d.get(k), list):
                return d[k]
    return []

def ids(rs):
    return {r.get("id") for r in rs if isinstance(r, dict) and r.get("id")}

def check_dir(label, path):
    print(f"\n===== {label} ({path}) =====")
    if not os.path.isdir(path):
        print("  NO EXISTE")
        return
    files = sorted(f for f in os.listdir(path) if f.endswith(".json"))
    bad = []
    for f in files:
        try:
            json.load(open(os.path.join(path, f), encoding="utf-8"))
        except Exception as e:
            bad.append((f, str(e)[:120]))
    print("  JSON:", len(files), "| inválidos:", bad if bad else "0")
    suites = rows(json.load(open(os.path.join(path, "suites.json"), encoding="utf-8"))) if os.path.exists(os.path.join(path, "suites.json")) else []
    tools = rows(json.load(open(os.path.join(path, "tools.json"), encoding="utf-8"))) if os.path.exists(os.path.join(path, "tools.json")) else []
    extras = rows(json.load(open(os.path.join(path, "tools_extras.json"), encoding="utf-8"))) if os.path.exists(os.path.join(path, "tools_extras.json")) else []
    all_ids = ids(tools) | ids(extras)
    dangling = []
    for s in suites:
        if not isinstance(s, dict):
            continue
        for t in (s.get("tools") or []):
            t = t.get("id") if isinstance(t, dict) else t
            if t and t not in all_ids:
                dangling.append((s.get("id"), t))
    print(f"  suites: {len(suites)} | tools.json: {len(tools)} | tools_extras: {len(extras)}")
    print("  refs sin solución:", dangling if dangling else "0")
    if suites and not tools:
        print("  ADVERTENCIA: suites sin tools.json")

check_dir("VIVO 2026-12-25", CUR)
check_dir("LEGADOS", LEG)

print("\n===== assets/catalog.json =====")
cat = json.load(open(CAT, encoding="utf-8"))
print("  version:", cat.get("version"), "| complete:", cat.get("complete"), "| source:", cat.get("source"))
print("  suites:", len(cat.get("suites", [])), "| tools:", len(cat.get("tools", [])), "| extras:", len(cat.get("extras", [])))
tool_ids = ids(cat.get("tools", []))
dangling = []
for s in cat.get("suites", []):
    for t in (s.get("tools") or []):
        t = t.get("id") if isinstance(t, dict) else t
        if t and t not in tool_ids:
            dangling.append((s.get("id"), t))
print("  refs suite->tool inexistentes:", dangling if dangling else "0")
suites_ids = ids(cat.get("suites", []))
print("  suites sin tools:", [s.get("id") for s in cat.get("suites", []) if not (s.get("tools") or [])] or "0")

print("\n===== comparación VIVO vs LEGADOS (ids) =====")
def ids_dir(name):
    p = os.path.join(CUR, name)
    if not os.path.exists(p):
        return set()
    return ids(rows(json.load(open(p, encoding="utf-8"))))
print("  suites VIVO-legados:", sorted(ids_dir("suites.json") - ids_dir(os.path.join("..", "legados", "suites.json"))) or "0")
print("  tools VIVO-legados:", sorted(ids_dir("tools.json") - ids_dir(os.path.join("..", "legados", "tools.json"))) or "0")
live_suites = rows(json.load(open(os.path.join(CUR, "suites.json"), encoding="utf-8")))
print("  últimas suites del backup:")
for s in live_suites[-6:]:
    print("   ", s.get("id"), "|", s.get("nombre") or s.get("name"), "| tools:", len(s.get("tools") or []))
cat_suites = ids(cat.get("suites", []))
print("  suites del backup no en catálogo:", sorted(ids_dir("suites.json") - cat_suites) or "0")
print("  suites del catálogo no en backup:", sorted(cat_suites - ids_dir("suites.json")) or "0")

sys.exit(0 if not bad else 1)