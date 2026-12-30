#!/usr/bin/env python3
"""Respaldo diario de datos Hubie SaaS — parametrizado por fecha.

Valida TODOS los JSON del repo, copia el catálogo vigente y los legados históricos
al snapshot del día (data/backup/YYYY-MM-DD/) y escribe el reporte QA.

Uso: python scripts/qa_backup_301230.py [fecha_cdmx] [nombre_reporte]
"""
import datetime
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
CAT = ROOT / "assets" / "catalog.json"
WCAT = ROOT / "worker" / "public" / "assets" / "catalog.json"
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


def count_list(doc):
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


def dupes(seq):
    seen, d = set(), []
    for v in seq:
        if v in seen and v not in d:
            d.append(v)
        seen.add(v)
    return d


def main():
    fecha = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=-6))).strftime("%Y-%m-%d")
    nombre = sys.argv[2] if len(sys.argv) > 2 else "qa_backup_%s.json" % datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=-6))).strftime("%m%d%H%M")
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cdmx = ahora - datetime.timedelta(hours=6)

    report = {
        "fecha_cdmx": fecha,
        "generado_utc": ahora.strftime("%Y-%m-%d %H:%M UTC"),
        "generado_cdmx": cdmx.strftime("%Y-%m-%d %H:%M CDMX"),
        "json_totales": 0,
        "json_validos": 0,
        "json_invalidos": [],
        "data_raiz": sorted(p.name for p in (ROOT / "data").iterdir()),
        "legados": {},
        "catalogo": {},
        "referencias": {},
        "copias_catalogo": {"id_identicas": [], "divergentes": []},
        "errores_criticos": [],
        "snapshot": {},
    }

    files = walk_jsons()
    report["json_totales"] = len(files)
    for p in files:
        try:
            json.loads(p.read_text(encoding="utf-8"))
            report["json_validos"] += 1
        except Exception as e:  # noqa: BLE001
            report["json_invalidos"].append(
                {"ruta": str(p.relative_to(ROOT)), "error": f"{type(e).__name__}: {e}"})

    # legados históricos (fuente histórica, no la del catálogo vigente)
    snap = OUT / fecha
    snap.mkdir(parents=True, exist_ok=True)
    for fn, key in LEG_MAP.items():
        p = OUT / "legados" / fn
        if not p.exists():
            report["legados"][key] = {"existe": False}
            report["errores_criticos"].append(f"Falta archivo crítico: {p.relative_to(ROOT)}")
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            report["legados"][key] = {"existe": True, "valido": False, "error": str(e)}
            continue
        items = count_list(doc)
        if not items and isinstance(doc, dict):
            items = list(doc.values())
        snap = OUT / fecha / fn
        if not snap.exists() or sha(snap) != sha(p):
            shutil.copy2(p, snap)
        report["legados"][key] = {
            "existe": True,
            "valido": True,
            "bytes": p.stat().st_size,
            "sha": sha(p)[:16],
            "entidades": len(items),
            "ids_duplicados": dupes(ids(items, "id", "clave", "code", "name")),
            "snapshot_existe": snap.exists(),
            "igual_snapshot": sha(snap) == sha(p),
        }

    # catálogo vigente
    doc, err = None, None
    try:
        doc = json.loads(CAT.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"
    if err:
        report["errores_criticos"].append(f"Catálogo no parseable: {err}")
        report["catalogo"] = {"valido": False, "error": err}
    else:
        suites = doc.get("suites") or []
        tools = doc.get("tools") or []
        extras = doc.get("extras") or []
        rules = doc.get("rules") or {}
        s_ids = {str(s.get("id")) for s in suites if isinstance(s, dict)}
        t_ids = {str(t.get("id") or t.get("code")) for t in tools if isinstance(t, dict)}
        e_ids = {str(e.get("id") or e.get("code")) for e in extras if isinstance(e, dict)}
        orphan_suite, orphan_tool = [], []
        for t in tools:
            if not isinstance(t, dict):
                continue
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
        report["catalogo"] = {
            "valido": True,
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
        report["referencias"] = {
            "tools_sin_suite": orphan_suite,
            "tools_sin_tool": orphan_tool,
            "total_referencias_faltantes": len(orphan_suite) + len(orphan_tool),
        }
        if report["referencias"]["total_referencias_faltantes"]:
            report["errores_criticos"].append("Referencias huérfanas en catálogo")

        # snapshot del día: catálogo vigente + copia del worker
        snap = OUT / fecha
        snap.mkdir(parents=True, exist_ok=True)
        snap_json = {}
        for fn, key in LEG_MAP.items():
            src = OUT / "legados" / fn
            if src.exists():
                dst = snap / fn
                if not dst.exists() or sha(src) != sha(dst):
                    shutil.copy2(src, dst)
                snap_json[fn] = sha(src)
        cat_root = OUT / f"{fecha}_catalog.json"
        if not cat_root.exists() or sha(CAT) != sha(cat_root):
            shutil.copy2(CAT, cat_root)
        snap_json["catalog.json"] = sha(CAT)
        cat_dst = snap / "catalog.json"
        if not cat_dst.exists() or sha(CAT) != sha(cat_dst):
            shutil.copy2(CAT, cat_dst)
        snap_json["catalog.json"] = sha(CAT)
        if WCAT.exists():
            wsnap = snap / "catalog-worker.json"
            if not wsnap.exists() or sha(WCAT) != sha(wsnap):
                shutil.copy2(WCAT, wsnap)
            snap_json["catalog-worker.json"] = sha(WCAT)
        report["snapshot"] = {
            "dir": f"data/backup/{fecha}",
            "archivos": sorted(p.name for p in snap.glob("*.json")),
            "sha": snap_json,
        }

    # copias del catálogo por SHA-256
    sha_cat = sha(CAT)
    for p in files:
        if p.resolve() == CAT.resolve():
            continue
        try:
            if sha(p) == sha_cat:
                report["copias_catalogo"]["id_identicas"].append(str(p.relative_to(ROOT)))
            elif p.name in ("catalog.json", "catalog-worker.json"):
                json.loads(p.read_text(encoding="utf-8"))
                report["copias_catalogo"]["divergentes"].append(str(p.relative_to(ROOT)))
                report["errores_criticos"].append(f"Copia de catálogo divergente: {p.name}")
        except Exception:  # noqa: BLE001
            pass
    report["copias_catalogo"]["total_id_identicas"] = len(report["copias_catalogo"]["id_identicas"])

    report["ok"] = not report["json_invalidos"] and not report["errores_criticos"]
    out_json = OUT / f"qa_backup_{nombre}.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())