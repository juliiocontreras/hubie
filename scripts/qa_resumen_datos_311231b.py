#!/usr/bin/env python3
"""Verificación de datos para 2026-12-31 ~08:30 CDMX (corre de respaldo).

Valida:
  1. Todo JSON del repo (sin node_modules/.git/__pycache__/.slim/html): parseo + claves duplicadas.
  2. Catálogo vigente (assets/catalog.json) y sus copias por SHA-256.
  3. Legados (data/backup/legados) y snapshot del día (data/backup/2026-12-31).
  4. Archivos críticos presentes.
Salida: JSON por stdout; código 1 si hay problemas.
"""
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".slim", "html"}

LEG_FILES = [
    "suites.json",
    "tools.json",
    "tools_extras.json",
    "servicios.json",
    "extras.json",
    "insumos.json",
    "reglas-cobro.json",
]
LEG_MAP = {
    "suites.json": "suites",
    "tools.json": "tools",
    "tools_extras.json": "tools_extras",
    "servicios.json": "servicios",
    "extras.json": "extras",
    "insumos.json": "insumos",
    "reglas-cobro.json": "reglas_cobro",
}


class DupKey(Exception):
    pass


def no_dup_pairs(pairs):
    seen = set()
    for k, _ in pairs:
        if k in seen:
            raise DupKey(f"clave duplicada: {k}")
        seen.add(k)
    return dict(pairs)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def walk_jsons():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for f in filenames:
            if f.endswith(".json"):
                out.append(Path(dirpath) / f)
    return sorted(out)


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    cdmx = now - datetime.timedelta(hours=6)
    fecha = cdmx.strftime("%Y-%m-%d")
    hora = cdmx.strftime("%H:%M")
    errores = []

    # 1) JSON del repo
    files = walk_jsons()
    invalidos = []
    for p in files:
        try:
            json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=no_dup_pairs)
        except Exception as e:  # noqa: BLE001
            invalidos.append(f"{p.relative_to(ROOT)}: {type(e).__name__}: {e}")
    errores.extend(f"JSON inválido: {x}" for x in invalidos)

    # 2) Catálogo vigente y copias
    cat = ROOT / "assets" / "catalog.json"
    wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
    cat_info = {}
    try:
        doc = json.loads(cat.read_text(encoding="utf-8"), object_pairs_hook=no_dup_pairs)
        suites = doc.get("suites") or []
        tools = doc.get("tools") or []
        extras = doc.get("extras") or []
        rules = doc.get("rules") or []
        cat_info = {
            "version": doc.get("version"),
            "complete": doc.get("complete"),
            "suites": len(suites),
            "tools": len(tools),
            "extras": len(extras),
            "reglas": len(rules),
            "sha": sha(cat),
        }
        # duplicados de id
        for campo, lista in (("suites", suites), ("tools", tools), ("extras", extras)):
            ids = [str(x.get("id") or x.get("slug") or x.get("name")) for x in lista if isinstance(x, dict)]
            dups = {i for i in ids if ids.count(i) > 1}
            if dups:
                errores.append(f"Catalogo: ids duplicados en {campo}: {sorted(dups)}")
    except Exception as e:  # noqa: BLE001
        errores.append(f"Catálogo vigente no parseable: {type(e).__name__}: {e}")

    # 3) Legados + snapshot del día
    snap = OUT / fecha
    legados = {}
    for fn in LEG_FILES:
        p = OUT / "legados" / fn
        if not p.exists():
            errores.append(f"Falta archivo crítico: data/backup/legados/{fn}")
            legados[LEG_MAP[fn]] = {"existe": False}
            continue
        try:
            items = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=no_dup_pairs)
            if isinstance(items, dict):
                items = list(items.values())
        except Exception as e:  # noqa: BLE001
            errores.append(f"Legado no parseable: data/backup/legados/{fn}: {e}")
            legados[LEG_MAP[fn]] = {"existe": True, "error": str(e)}
            continue
        dst = snap / fn
        if not dst.exists():
            errores.append(f"Falta snapshot del día: data/backup/{fecha}/{fn}")
        elif sha(dst) != sha(p):
            errores.append(f"Snapshot divergente: data/backup/{fecha}/{fn}")
        legados[LEG_MAP[fn]] = {"existe": True, "entidades": len(items), "sha": sha(p)}

    # 4) Copias del catálogo y archivos críticos
    copias_ok, copias_bad = [], []
    if cat_info.get("sha"):
        for p in files:
            if p.resolve() == cat.resolve():
                continue
            if sha(p) == cat_info["sha"]:
                copias_ok.append(str(p.relative_to(ROOT)))
            elif p.name in ("catalog.json", "catalog-worker.json"):
                copias_bad.append(str(p.relative_to(ROOT)))
                errores.append(f"Copia de catálogo divergente: {p.name}")

    criticos = [
        cat,
        wcat,
        OUT / "2026-12-31_catalog.json",
    ] + [OUT / "legados" / f for f in LEG_FILES] + [
        snap / f for f in LEG_FILES + ["catalog.json", "catalog-worker.json"]
    ]
    faltan = [str(p.relative_to(ROOT)) for p in criticos if not p.exists()]
    errores.extend(f"Falta archivo crítico: {x}" for x in faltan)

    # 5) Snapshot de catálogos
    snap_cat = snap / "catalog.json"
    snap_wcat = snap / "catalog-worker.json"
    if snap_cat.exists() and cat_info.get("sha"):
        if sha(snap_cat) != cat_info["sha"]:
            errores.append("Snapshot catalog.json divergente del vigente")
    if snap_wcat.exists() and wcat.exists():
        if sha(snap_wcat) != sha(wcat):
            errores.append("Snapshot catalog-worker.json divergente del worker")

    ok = not invalidos and not errores
    print(json.dumps({
        "fecha": fecha,
        "hora_cdmx": hora,
        "estado": "OK" if ok else "ERROR",
        "json_totales": len(files),
        "json_validos": len(files) - len(invalidos),
        "invalidos": invalidos,
        "errores": errores,
        "catalogo": cat_info,
        "catalogo_copias": len(copias_ok),
        "catalogo_divergentes": copias_bad,
        "faltan_criticos": faltan,
        "legados": legados,
        "snapshot_json": len(list(snap.glob("*.json"))) if snap.exists() else 0,
    }, ensure_ascii=False, indent=1, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())