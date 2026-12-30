#!/usr/bin/env python3
"""Verificación independiente del respaldo de datos Hubie (29/12/2026 23:19 CDMX)."""
import datetime
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
CAT = ROOT / "assets" / "catalog.json"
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
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cdmx = ahora - datetime.timedelta(hours=6)
    report = {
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
    }

    files = walk_jsons()
    report["json_totales"] = len(files)
    for p in files:
        try:
            json.loads(p.read_text(encoding="utf-8"))
            report["json_validos"] += 1
        except Exception as e:  # noqa: BLE001
            report["json_invalidos"].append({"ruta": str(p.relative_to(ROOT)), "error": f"{type(e).__name__}: {e}"})

    # legados históricos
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
        report["legados"][key] = {
            "existe": True,
            "valido": True,
            "bytes": p.stat().st_size,
            "sha": sha(p)[:16],
            "entidades": len(items),
            "ids_duplicados": dupes(ids(items, "id", "clave", "code", "name")),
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
        suites, tools, extras = doc.get("suites") or [], doc.get("tools") or [], doc.get("extras") or []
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

    # copias del catálogo por SHA-256
    sha_cat = sha(CAT)
    for p in files:
        if p.resolve() == CAT.resolve():
            continue
        try:
            if sha(p) == sha_cat:
                report["copias_catalogo"]["id_identicas"].append(str(p.relative_to(ROOT)))
            elif p.name in ("catalog.json", "catalog-worker.json"):
                doc2 = json.loads(p.read_text(encoding="utf-8"))
                report["copias_catalogo"]["divergentes"].append(str(p.relative_to(ROOT)))
                report["errores_criticos"].append(f"Copia de catálogo divergente: {p.name}")
        except Exception:  # noqa: BLE001
            pass
    report["copias_catalogo"]["total_id_identicas"] = len(report["copias_catalogo"]["id_identicas"])

    # snapshot del día
    snap = OUT / cdmx.strftime("%Y-%m-%d")
    snap_json = {}
    for fn, key in LEG_MAP.items():
        src = OUT / "legados" / fn
        if src.exists():
            dst = snap / fn
            if not dst.exists() or sha(src) != sha(dst):
                import shutil
                shutil.copy2(src, dst)
            snap_json[fn] = sha(src)
    cat_root = OUT / f"{cdmx.strftime('%Y-%m-%d')}_catalog.json"
    if not cat_root.exists() or sha(CAT) != sha(cat_root):
        import shutil
        shutil.copy2(CAT, cat_root)
    snap_json["catalog.json"] = sha(CAT)
    cat_dst = snap / "catalog.json"
    if not cat_dst.exists() or sha(CAT) != sha(cat_dst):
        import shutil
        shutil.copy2(CAT, cat_dst)
    wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
    if wcat.exists():
        wsnap = snap / "catalog-worker.json"
        if not wsnap.exists() or sha(wcat) != sha(wsnap):
            import shutil
            shutil.copy2(wcat, wsnap)
        snap_json["catalog-worker.json"] = sha(wcat)
    report["snapshot"] = {
        "dir": str(snap.relative_to(ROOT)),
        "archivos": sorted(p.name for p in snap.glob("*.json")),
        "sha": snap_json,
    }

    report["ok"] = not report["json_invalidos"] and not report["errores_criticos"]
    out_json = OUT / "qa_backup_291229_2319.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())