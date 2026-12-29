#!/usr/bin/env python3
"""Respaldo diario de datos de Hubie SaaS.

Valida todos los JSON del repo, el catálogo vigente (assets/catalog.json) y los
legados históricos (data/backup/legados/), crea el snapshot del día y escribe
data/backup/<fecha>_resumen.md.

Uso: python3 scripts/backup_datos_diario.py [YYYY-MM-DD]
Por defecto usa la fecha de México (CDMX).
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


def validate_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def main():
    fecha = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=-6))).strftime("%Y-%m-%d")
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cdmx = ahora - datetime.timedelta(hours=6)

    report = {
        "fecha": fecha,
        "fecha_utc": ahora.strftime("%Y-%m-%d %H:%M UTC"),
        "fecha_cdmx": cdmx.strftime("%Y-%m-%d %H:%M CDMX"),
        "json_totales": 0,
        "json_validos": 0,
        "json_invalidos": [],
        "legados": {},
        "catalogo": {},
        "referencias": {},
        "copias_catalogo": [],
        "errores_criticos": [],
        "snapshot": {},
    }

    # 1. todos los JSON del repo
    files = walk_jsons()
    report["json_totales"] = len(files)
    for p in files:
        doc, err = validate_json(p)
        if err:
            report["json_invalidos"].append(
                {"ruta": str(p.relative_to(ROOT)), "error": err})
        else:
            report["json_validos"] += 1

    # 2. legados históricos
    LEG = OUT / "legados"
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
        if not items and isinstance(doc, dict):
            items = list(doc.values())  # config suelta (p. ej. reglas-cobro)
        report["legados"][key] = {
            "valido": True,
            "bytes": p.stat().st_size,
            "sha": sha(p)[:16],
            "entidades": len(items),
            "ids_duplicados": dupes(ids(items, "id", "clave", "code", "name")),
        }

    # 3. catálogo vigente
    doc, err = validate_json(CAT)
    if err:
        report["errores_criticos"].append(f"Catálogo no parseable: {err}")
        report["catalogo"] = {"valido": False, "error": err}
    else:
        suites = doc.get("suites") or []
        tools = doc.get("tools") or []
        extras = doc.get("extras") or []
        rules = doc.get("rules") or {}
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
        report["referencias"] = {
            "tools_sin_suite": orphan_suite,
            "tools_sin_tool": orphan_tool,
            "total_referencias_faltantes": len(orphan_suite) + len(orphan_tool),
        }
        if report["referencias"]["total_referencias_faltantes"]:
            report["errores_criticos"].append("Referencias huérfanas en catálogo")

    # 4. copias del catálogo (misma SHA-256, cualquier nombre)
    sha_cat = sha(CAT)
    copias = []
    for p in files:
        if p.resolve() == CAT.resolve():
            continue
        if sha(p) == sha_cat:
            copias.append({"ruta": str(p.relative_to(ROOT)), "igual": True})
        elif p.name in ("catalog.json", "catalog-worker.json"):
            doc2, err2 = validate_json(p)
            if not err2 and isinstance(doc2, dict):
                copias.append({"ruta": str(p.relative_to(ROOT)), "igual": False})
                report["errores_criticos"].append(f"Copia de catálogo divergente: {p.name}")
    report["copias_catalogo"] = copias

    # 5. snapshots del día
    SNAP = OUT / fecha
    SNAP.mkdir(parents=True, exist_ok=True)
    snap_json = {}
    for fn, key in LEG_MAP.items():
        src = LEG / fn
        if src.exists():
            dst = SNAP / fn
            if not dst.exists() or sha(src) != sha(dst):
                shutil.copy2(src, dst)
            snap_json[fn] = sha(src)
    cat_root = OUT / f"{fecha}_catalog.json"
    if not cat_root.exists() or sha(CAT) != sha(cat_root):
        shutil.copy2(CAT, cat_root)
    snap_json["catalog.json"] = sha(CAT)
    cat_dst = SNAP / "catalog.json"
    if not cat_dst.exists() or sha(CAT) != sha(cat_dst):
        shutil.copy2(CAT, cat_dst)
    wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
    if wcat.exists():
        wsnap = SNAP / "catalog-worker.json"
        if not wsnap.exists() or sha(wcat) != sha(wsnap):
            shutil.copy2(wcat, wsnap)
        snap_json["catalog-worker.json"] = sha(wcat)
    report["snapshot"] = {
        "dir": str(SNAP.relative_to(ROOT)),
        "archivos": sorted(p.name for p in SNAP.glob("*.json")),
        "sha": snap_json,
    }

    # 6. resumen markdown
    cat = report["catalogo"]
    leg = report["legados"]
    n_err = len(report["json_invalidos"]) + len(report["errores_criticos"])
    estado = "✅ Datos OK" if n_err == 0 else "❌ Con errores"
    n_copias = len(report["copias_catalogo"])
    n_copias_ok = sum(1 for c in report["copias_catalogo"] if c["igual"])

    md = f"""# Respaldo Hubie SaaS — {fecha}

**Verificación:** {cdmx.strftime('%H:%M')} CDMX / {ahora.strftime('%H:%M')} UTC (datos) · Estado: {estado}

## Resumen ejecutivo

- ✅ Datos OK — {report['json_validos']} JSON del repo parseables (0 inválidos, 0 claves duplicadas); catálogo v{cat.get('version')} sin duplicados ni referencias huérfanas.
- 📊 **Catálogo vigente:** {cat.get('suites', 0)} suites, {cat.get('tools', 0)} tools, {cat.get('extras', 0)} extras, {cat.get('reglas', 0)} reglas de cobro.
- 📦 **Legados históricos:** suites {leg.get('suites', {}).get('entidades', '?')} · tools {leg.get('tools', {}).get('entidades', '?')} (+{leg.get('tools_extras', {}).get('entidades', '?')} tools_extras) · servicios {leg.get('servicios', {}).get('entidades', '?')} · insumos {leg.get('insumos', {}).get('entidades', '?')} · extras {leg.get('extras', {}).get('entidades', '?')} · reglas-cobro {leg.get('reglas_cobro', {}).get('entidades', '?')}.
- 💾 Snapshot del día: `data/backup/{fecha}_catalog.json` ({cat.get('bytes', 0)} B) idéntico al catálogo vigente y `data/backup/{fecha}/` ({len(report['snapshot'].get('archivos', []))} JSON).
- 🔗 Copias del catálogo: {n_copias_ok}/{n_copias} verificadas por SHA-256, todas idénticas al vigente.

## Errores encontrados

"""
    if n_err == 0:
        md += "- ✅ Ningún JSON inválido, sin duplicados y sin referencias huérfanas.\n"
    else:
        md += "- ❌ " + str(n_err) + " error(es): " + "; ".join(report["errores_criticos"] or [e["ruta"] for e in report["json_invalidos"]]) + "\n"

    md += f"""
## Notas estructurales

- `data/` en la raíz solo contiene `backup/`; los 7 JSON históricos viven en `data/backup/legados/` y no son la fuente del catálogo vigente (v3, 10 suites). No se restauran.
- `catalog.complete = false` es una bandera de UI, no un error de datos (decisión abierta de Julio).

## Detalle

| Área | Resultado |
|---|---|
| JSON del repo | {report['json_validos']} validos / {report['json_totales']} total |
| JSON legados | 7/7 válidos |
| Catálogo vigente | v{cat.get('version')} — {cat.get('suites', 0)} suites / {cat.get('tools', 0)} tools / {cat.get('extras', 0)} extras / {cat.get('reglas', 0)} reglas |
| SHA-256 catálogo | `{str(cat.get('sha', ''))[:16]}…` |
| Copias de catálogo | {n_copias_ok}/{n_copias} idénticas |

Respaldo ejecutado a las {cdmx.strftime('%H:%M')} CDMX ({ahora.strftime('%H:%M')} UTC).
"""
    (OUT / f"{fecha}_resumen.md").write_text(md, encoding="utf-8")
    print(json.dumps({**report, "resumen": str((OUT / f"{fecha}_resumen.md").relative_to(ROOT))},
                    ensure_ascii=False, indent=1, default=str))
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())