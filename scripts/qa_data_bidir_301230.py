import json, os, sys

ROOT = r"C:/Users/julii/hubie"
DAY = os.path.join(ROOT, "data", "backup", "2026-12-30")

def load(p):
    return json.load(open(p, encoding="utf-8-sig"))

tools = load(os.path.join(DAY, "tools.json"))
extras = load(os.path.join(DAY, "tools_extras.json"))
suites = load(os.path.join(DAY, "suites.json"))

problems = []

def by_id(rows):
    return {r["id"]: r for r in rows}

T = by_id(tools)
X = by_id(extras)
S = by_id(suites)

print("tools:", len(tools), "extras:", len(extras), "suites:", len(suites))

# 1) suite.tools existen (tools o extras)
for sid, s in S.items():
    for t in s.get("tools", []):
        if t not in T and t not in X:
            problems.append(f"suite {sid} referencia herramienta inexistente: {t}")

# 2) tool.compatibilidad existen como suites
for tid, t in {**T, **X}.items():
    for sid in t.get("compatibilidad", []):
        if sid not in S:
            problems.append(f"herramienta {tid} tiene compatibilidad con suite inexistente: {sid}")

# 3) bidireccionalidad: si una suite usa una tool, la tool debe declarar la suite.
# Las herramientas globales (grupo core / nivel base) se asumen en todas las suites.
GLOBALES = {"core", "base"}
for sid, s in S.items():
    for t in s.get("tools", []):
        for pool, label in ((T, "tools"), (X, "extras")):
            if t in pool:
                if sid not in pool[t].get("compatibilidad", []) and pool[t].get("grupo") not in GLOBALES and pool[t].get("nivel") not in GLOBALES:
                    problems.append(f"asimetría: suite {sid} usa {t} pero {label} no lo declara")

# 4) duplicados
for name, rows in (("tools", tools), ("extras", extras), ("suites", suites)):
    ids = [r["id"] for r in rows]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        problems.append(f"ids duplicados en {name}: {sorted(dup)}")

# 5) huérfanas: tools que ningún suite usa (es válido si son extras/standalone)
used = {t for s in S.values() for t in s.get("tools", [])}
orphans = sorted((set(T) | set(X)) - used)
print("herramientas no usadas por ninguna suite:", len(orphans))

# 6) precios coherentes (setup > 0, tools con precio 0 en base)
print("\n=== Detalle huérfanas ===")
for tid in orphans:
    t = T.get(tid) or X.get(tid)
    print(f"  {tid} | {t.get('nombre')} | grupo={t.get('grupo')} nivel={t.get('nivel')} precio={t.get('precio_unico')} | compat={len(t.get('compatibilidad', []))} suites")

print("\n=== Suites y su catálogo ===")
for sid, s in S.items():
    print(f"  {sid} | {s.get('nombre')} | tools={len(s.get('tools', []))} | setup={s.get('precios', {}).get('setup')}")

print("\nPROBLEMAS:", len(problems))
for p in problems:
    print(" -", p)