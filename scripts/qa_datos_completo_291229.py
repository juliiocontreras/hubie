import json, os, hashlib, glob
from collections import Counter

ROOT = r"C:/Users/julii/hubie"
BASE = os.path.join(ROOT, "data", "backup")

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

print("== días respaldados ==")
days = sorted(d for d in os.listdir(BASE) if os.path.isdir(os.path.join(BASE, d)))
print(days)

total_problemas = 0
for day in days:
    p = os.path.join(BASE, day)
    sp, tp, xp = (os.path.join(p, n) for n in ("suites.json", "tools.json", "tools_extras.json"))
    if not (os.path.exists(sp) and os.path.exists(tp)):
        continue
    suites = rows(json.load(open(sp, encoding="utf-8-sig")))
    tools = ids(rows(json.load(open(tp, encoding="utf-8-sig"))))
    extras = ids(rows(json.load(open(xp, encoding="utf-8-sig")))) if os.path.exists(xp) else set()
    all_tools = tools | extras
    missing = [(s.get("id"), t) for s in suites for t in (s.get("tools") or []) if t not in all_tools]
    dups = {k: v for k, v in Counter(r.get("id") for r in suites if isinstance(r, dict) and r.get("id")).items() if v > 1}
    dup_t = {k: v for k, v in Counter(r.get("id") for r in rows(json.load(open(tp, encoding="utf-8-sig"))) if isinstance(r, dict) and r.get("id")).items() if v > 1}
    total_problemas += len(missing) + len(dups) + len(dup_t)
    print(f"{day}: suites={len(suites)} tools={len(tools)} extras={len(extras)} refs_faltantes={len(missing)} dup_suites={len(dups)} dup_tools={len(dup_t)}")

print("\nproblemas data/:", total_problemas)

print("\n== catálogos y hashes ==")
paths = [
    os.path.join(ROOT, "assets", "catalog.json"),
    os.path.join(ROOT, "worker", "public", "assets", "catalog.json"),
] + sorted(glob.glob(os.path.join(BASE, "*_catalog.json")))
seen = {}
for p in paths:
    if not os.path.exists(p):
        print("NO EXISTE", p)
        continue
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    seen.setdefault(h, []).append(os.path.relpath(p, ROOT))
    d = json.load(open(p, encoding="utf-8-sig"))
    print(f"{os.path.relpath(p, ROOT)}: v{d.get('version')} suites={len(d.get('suites') or [])} tools={len(d.get('tools') or [])} extras={len(d.get('extras') or [])}")

print("\nhashes distintos:", len(seen))
for h, ps in seen.items():
    print(h[:12], len(ps), "copias")
    if len(ps) > 1:
        print("   ", ps)