import json, os, hashlib, shutil, sys, datetime
from pathlib import Path

ROOT = Path(r"C:\Users\julii\hubie")
OUT = ROOT / "data" / "backup"
TODAY = "2026-12-27"
SNAP = OUT / TODAY

EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".slim", "html"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def walk_jsons():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for f in filenames:
            if f.endswith(".json"):
                out.append(Path(dirpath) / f)
    return sorted(out)


def count_list(doc):
    """Return list of entities in a config JSON, trying common shapes."""
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in ("suites", "tools", "services", "servicios", "extras", "insumos",
                    "reglas", "reglas-cobro", "items", "data", "config"):
            if key in doc and isinstance(doc[key], list):
                return doc[key]
    return []


def ids(items, *fields):
    for f in fields:
        vals = [str(i.get(f)) for i in items if isinstance(i, dict) and i.get(f) is not None]
        if vals:
            return vals
    return []


def validate_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


def dupes(seq):
    seen, d = set(), []
    for v in seq:
        if v in seen and v not in d:
            d.append(v)
        seen.add(v)
    return d


report = {
    "fecha_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "archivos_json_totales": 0,
    "json_validos": 0,
    "json_invalidos": [],
    "legados": {},
    "catalogo": {},
    "referencias": {},
    "copias_catalogo": [],
    "errores_criticos": [],
}

# 1. all repo JSON
files = walk_jsons()
report["archivos_json_totales"] = len(files)
for p in files:
    doc, err = validate_json(p)
    if err:
        report["json_invalidos"].append({"ruta": str(p.relative_to(ROOT)), "error": err})
    else:
        report["json_validos"] += 1

# 2. legados
LEG = ROOT / "data" / "backup" / "legados"
LEG_MAP = {
    "suites.json": "suites",
    "tools.json": "tools",
    "tools_extras.json": "tools_extras",
    "servicios.json": "servicios",
    "extras.json": "extras",
    "insumos.json": "insumos",
    "reglas-cobro.json": "reglas_cobro",
}
for fn, key in LEG_MAP.items():
    p = LEG / fn
    if not p.exists():
        report["legados"][key] = {"existe": False}
        report["errores_criticos"].append(f"Falta archivo crítico: {p}")
        continue
    doc, err = validate_json(p)
    if err:
        report["legados"][key] = {"valido": False, "error": err}
        continue
    items = count_list(doc)
    report["legados"][key] = {
        "valido": True,
        "bytes": p.stat().st_size,
        "sha": sha(p)[:16],
        "entidades": len(items),
        "ids_duplicados": dupes(ids(items, "id", "clave", "code", "name")),
    }

# 3. catalog
CAT = ROOT / "assets" / "catalog.json"
doc, err = validate_json(CAT)
if err:
    report["errores_criticos"].append(f"Catálogo no parseable: {err}")
else:
    suites = doc.get("suites") or []
    tools = doc.get("tools") or []
    extras = doc.get("extras") or []
    rules = doc.get("rules") or {}
    report["catalogo"] = {
        "version": doc.get("version"),
        "complete": doc.get("complete"),
        "currency": doc.get("currency"),
        "suites": len(suites),
        "tools": len(tools),
        "extras": len(extras),
        "reglas": len(rules) if isinstance(rules, dict) else 0,
        "bytes": CAT.stat().st_size,
        "sha": sha(CAT),
        "ids_duplicados": {
            "suites": dupes(ids(suites, "id")),
            "tools": dupes(ids(tools, "id", "code", "name")),
            "extras": dupes(ids(extras, "id", "code", "name")),
        },
        "reglas_detalle": rules if isinstance(rules, dict) else {},
    }
    s_ids = {str(s.get("id")) for s in suites if isinstance(s, dict)}
    t_ids = {str(t.get("id") or t.get("code")) for t in tools if isinstance(t, dict)}
    e_ids = {str(e.get("id") or e.get("code")) for e in extras if isinstance(e, dict)}
    # reference checks: tools pointing to suites/extras
    orphan_suite, orphan_tool = [], []
    for t in tools:
        if isinstance(t, dict):
            sid = t.get("suiteId") or t.get("suite_id")
            if sid and str(sid) not in s_ids:
                orphan_suite.append(str(t.get("id") or t.get("code") or t))
            tid = t.get("toolId") or t.get("tool_id")
            if tid and str(tid) not in t_ids:
                orphan_tool.append(str(t.get("id") or t.get("code") or t))
    for e in extras:
        if isinstance(e, dict):
            tid = e.get("toolId") or e.get("tool_id")
            if tid and str(tid) not in t_ids:
                orphan_tool.append("extras:" + str(e.get("id") or e.get("code") or e))
    report["referencias"] = {
        "tools_sin_suite": orphan_suite,
        "tools_sin_tool": orphan_tool,
        "total_referencias_faltantes": len(orphan_suite) + len(orphan_tool),
    }
    if report["referencias"]["total_referencias_faltantes"]:
        report["errores_criticos"].append("Referencias huérfanas en catálogo")

# 4. copies of catalog
copias = []
for p in files:
    if p.resolve() == CAT.resolve():
        continue
    if p.name in ("catalog.json", "catalog-worker.json"):
        doc2, err2 = validate_json(p)
        if not err2 and isinstance(doc2, dict):
            same = sha(p) == sha(CAT)
            copias.append({"ruta": str(p.relative_to(ROOT)), "igual": same})
            if not same:
                report["errores_criticos"].append(f"Copia de catálogo divergente: {p.name}")
report["copias_catalogo"] = copias

# 5. snapshot dir
SNAP.mkdir(parents=True, exist_ok=True)
snap_json = {}
for fn, key in LEG_MAP.items():
    src = LEG / fn
    if src.exists():
        dst = SNAP / fn
        if not dst.exists() or sha(src) != sha(dst):
            shutil.copy2(src, dst)
        snap_json[fn] = sha(src)
cat_dst = SNAP / "catalog.json"
if not cat_dst.exists() or sha(CAT) != sha(cat_dst):
    shutil.copy2(CAT, cat_dst)
snap_json["catalog.json"] = sha(CAT)
# worker catalog copy
wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
if wcat.exists() and sha(wcat) != sha(SNAP / "catalog-worker.json"):
    shutil.copy2(wcat, SNAP / "catalog-worker.json")
snap_json["catalog-worker.json"] = sha(wcat) if wcat.exists() else None

report["snapshot"] = {"dir": str(SNAP.relative_to(ROOT)), "files": sorted(p.name for p in SNAP.glob("*.json")),
                     "sha": snap_json}

print(json.dumps(report, ensure_ascii=False, indent=1, default=str))