#!/usr/bin/env python3
"""QA de datos de Hubie — respaldo 2026-12-29 21:xx.

Verifica:
1. Todos los JSON del repo parseables, sin claves duplicadas.
2. Catálogo vigente: conteo, IDs duplicados, referencias huérfanas.
3. Legados (data/backup/legados) vs snapshot del día (data/backup/2026-12-29).
4. Copias del catálogo por SHA-256.
5. Faltantes de archivos críticos.

Salida: JSON a stdout y resumen en data/backup/verificacion_datos_291229_bak.json
"""
import datetime
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
CAT = ROOT / "assets" / "catalog.json"
WCAT = ROOT / "worker" / "public" / "assets" / "catalog.json"
LEG = OUT / "legados"
SNAP = OUT / "2026-12-29"
EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".slim", "html"}

LEG_MAP = {
    "suites.json": "suites",
    "tools.json": "tools",
    "tools_extras.json": "tools_extras",
    "servicios.json": "servicios",
    "extras.json": "extras",
    "insumos.json": "insumos",
    "reglas-cobro.json": "reglas_cobro",
}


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


def no_dupes_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            d.setdefault("_dupes", []).append(k)
        d[k] = v
    return d


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=no_dupes_hook)


def items_of(doc):
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        for key in ("suites", "tools", "services", "servicios", "extras", "insumos",
                    "reglas", "reglas-cobro", "items", "data", "config"):
            if key in doc and isinstance(doc[key], list):
                return doc[key]
        return list(doc.values())
    return []


def ids_of(items, *fields):
    vals = []
    for i in items:
        if not isinstance(i, dict):
            continue
        for f in fields:
            if i.get(f) is not None:
                vals.append(str(i[f]))
                break
    return vals


def dupes(seq):
    seen, d = set(), []
    for v in seq:
        if v in seen and v not in d:
            d.append(v)
        seen.add(v)
    return d


def main():
    report = {
        "fecha": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6))).strftime("%Y-%m-%d %H:%M CDMX"),
        "json": {},
        "catalogo": {},
        "legados": {},
        "snapshot": {},
        "copias_catalogo": {},
        "faltantes": [],
        "errores": [],
    }

    files = walk_jsons()
    report["json"] = {"totales": len(files), "validos": 0, "invalidos": [], "claves_duplicadas": []}
    for p in files:
        try:
            doc = load(p)
            report["json"]["validos"] += 1
            if isinstance(doc, dict) and doc.get("_dupes"):
                report["json"]["claves_duplicadas"].append(
                    {"ruta": str(p.relative_to(ROOT)), "claves": doc["_dupes"]})
        except Exception as e:  # noqa: BLE001
            report["json"]["invalidos"].append({"ruta": str(p.relative_to(ROOT)), "error": f"{type(e).__name__}: {e}"})

    # Catálogo vigente
    try:
        cat = load(CAT)
        suites, tools, extras = cat.get("suites") or [], cat.get("tools") or [], cat.get("extras") or []
        rules = cat.get("rules") or {}
        s_ids, t_ids, e_ids = (ids_of(suites, "id"), ids_of(tools, "id", "code", "name"), ids_of(extras, "id", "code", "name"))
        orphan_suite, orphan_tool = [], []
        for t in tools:
            sid = t.get("suiteId") or t.get("suite_id")
            if sid and str(sid) not in set(s_ids):
                orphan_suite.append(str(t.get("id") or t.get("code") or t))
            tid = t.get("toolId") or t.get("tool_id")
            if tid and str(tid) not in set(t_ids):
                orphan_tool.append(str(t.get("id") or t.get("code") or t))
        for e in extras:
            tid = e.get("toolId") or e.get("tool_id")
            if tid and str(tid) not in set(t_ids):
                orphan_tool.append("extras:" + str(e.get("id") or e.get("code") or e))
        report["catalogo"] = {
            "version": cat.get("version"),
            "complete": cat.get("complete"),
            "suites": len(suites), "tools": len(tools), "extras": len(extras),
            "reglas": len(rules) if isinstance(rules, dict) else 0,
            "sha": sha(CAT),
            "ids_duplicados": {"suites": dupes(s_ids), "tools": dupes(t_ids), "extras": dupes(e_ids)},
            "referencias_faltantes": {"tools_sin_suite": orphan_suite, "tools_sin_tool": orphan_tool},
        }
        if report["catalogo"]["ids_duplicados"] and any(report["catalogo"]["ids_duplicados"].values()):
            report["errores"].append("IDs duplicados en catálogo")
        if orphan_suite or orphan_tool:
            report["errores"].append("Referencias huérfanas en catálogo")
    except Exception as e:  # noqa: BLE001
        report["errores"].append(f"Catálogo no parseable: {e}")

    # Legados y comparación con snapshot
    for fn, key in LEG_MAP.items():
        p = LEG / fn
        entry = {"existe": p.exists()}
        if p.exists():
            try:
                doc = load(p)
                entry["valido"] = True
                entry["entidades"] = len(items_of(doc))
                entry["sha"] = sha(p)
                if key == "reglas_cobro":
                    entry["entidades"] = len(doc) if isinstance(doc, dict) else len(items_of(doc))
            except Exception as e:  # noqa: BLE001
                entry["valido"] = False
                entry["error"] = str(e)
                report["errores"].append(f"Legado inválido: {fn}")
        sp = SNAP / fn
        entry["snapshot_existe"] = sp.exists()
        if p.exists() and sp.exists():
            entry["igual_snapshot"] = sha(p) == sha(sp)
            if not entry["igual_snapshot"]:
                report["errores"].append(f"Snapshot divergente del legado: {fn}")
        report["legados"][key] = entry

    # Snapshot del día vs legados (inversamente) y catálogos
    report["snapshot"] = {"dir": str(SNAP.relative_to(ROOT)), "json": sorted(p.name for p in SNAP.glob("*.json"))}

    # Copias del catálogo
    sha_cat = sha(CAT)
    copias = []
    for p in files:
        if p.resolve() == CAT.resolve():
            continue
        if sha(p) == sha_cat:
            copias.append(str(p.relative_to(ROOT)))
        elif p.name in ("catalog.json", "catalog-worker.json"):
            report["errores"].append(f"Copia de catálogo divergente: {p}")
    report["copias_catalogo"] = {"idénticas": len(copias), "total_evaluadas": len(copias), "rutas": copias}

    # Catálogo del worker
    if WCAT.exists():
        report["copias_catalogo"]["worker_igual"] = sha(WCAT) == sha_cat
        if sha(WCAT) != sha_cat:
            report["errores"].append("catalog-worker.json divergente")
    else:
        report["faltantes"].append("worker/public/assets/catalog.json")

    # Faltantes críticos
    for fn in LEG_MAP:
        if not (LEG / fn).exists():
            report["faltantes"].append(f"data/backup/legados/{fn}")
    if not CAT.exists():
        report["faltantes"].append("assets/catalog.json")
    if report["faltantes"]:
        report["errores"].append("Faltan archivos críticos")

    report["estado"] = "OK" if not report["errores"] else "ERROR"

    dest = OUT / "verificacion_datos_291229_bak.json"
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()