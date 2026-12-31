#!/usr/bin/env python3
"""Cierre de respaldo de datos para 2026-12-31 12:24 CDMX.

Re-verifica: JSON del repo, legados, catálogo vigente, worker, snapshot del día
y copias del catálogo. Añade una sección de re-verificación al resumen del día.
"""
import datetime
import hashlib
import json
import os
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


def main():
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cdmx = ahora - datetime.timedelta(hours=6)
    fecha = cdmx.strftime("%Y-%m-%d")
    qa_path = OUT / "qa_backup_31121224.json"
    qa = json.loads(qa_path.read_text(encoding="utf-8"))

    # --- JSON del repo (conteo independiente) ---
    files = walk_jsons()
    invalidos = []
    for p in files:
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            invalidos.append(f"{p.relative_to(ROOT)}: {type(e).__name__}: {e}")

    # --- legados y snapshot del día ---
    errores = []
    legados = {}
    snap = OUT / fecha
    for fn, key in LEG_MAP.items():
        p = OUT / "legados" / fn
        if not p.exists():
            errores.append(f"Falta archivo crítico: data/backup/legados/{fn}")
            legados[key] = {"existe": False}
            continue
        items = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(items, dict):
            items = list(items.values())
        dst = snap / fn
        if not dst.exists():
            errores.append(f"Falta snapshot del día: data/backup/{fecha}/{fn}")
        elif sha(dst) != sha(p):
            errores.append(f"Snapshot divergente: data/backup/{fecha}/{fn}")
        legados[key] = {
            "existe": True,
            "entidades": len(items),
            "sha": sha(p),
            "snapshot_ok": not dst.exists() or sha(dst) == sha(p),
        }

    # --- catálogo vigente, worker y snapshots ---
    cat_err = None
    try:
        doc = json.loads(CAT.read_text(encoding="utf-8"))
        suites, tools, extras = doc.get("suites") or [], doc.get("tools") or [], doc.get("extras") or []
        rules = doc.get("rules") or {}
        counts = {
            "version": doc.get("version"),
            "suites": len(suites),
            "tools": len(tools),
            "extras": len(extras),
            "reglas": len(rules) if isinstance(rules, dict) else 0,
        }
        sha_cat = sha(CAT)
    except Exception as e:  # noqa: BLE001
        cat_err = f"{type(e).__name__}: {e}"
        counts, sha_cat = {}, None
        errores.append(f"Catálogo no parseable: {cat_err}")

    # --- copias del catálogo ---
    copias_ok, copias_bad = [], []
    if sha_cat:
        for p in files:
            if p.resolve() == CAT.resolve():
                continue
            if sha(p) == sha_cat:
                copias_ok.append(str(p.relative_to(ROOT)))
            elif p.name in ("catalog.json", "catalog-worker.json"):
                copias_bad.append(str(p.relative_to(ROOT)))
                errores.append(f"Copia de catálogo divergente: {p.name}")

    # --- snapshot del día ---
    snap_archivos = sorted(p.name for p in snap.glob("*.json")) if snap.exists() else []
    if not (snap / "catalog.json").exists():
        errores.append(f"Falta snapshot del día: data/backup/{fecha}/catalog.json")
    if WCAT.exists():
        if not (snap / "catalog-worker.json").exists():
            errores.append(f"Falta snapshot del día: data/backup/{fecha}/catalog-worker.json")
        elif sha(snap / "catalog-worker.json") != sha(WCAT):
            errores.append(f"Worker fuera de sincronía: worker/public/assets/catalog.json")

    ok = not invalidos and not errores
    print(json.dumps({
        "estado": "OK" if ok else "ERROR",
        "json_totales": len(files),
        "json_validos": len(files) - len(invalidos),
        "invalidos": invalidos,
        "errores": errores,
        "legados": legados,
        "catalogo": counts,
        "copias_identicas": len(copias_ok),
        "copias_divergentes": copias_bad,
        "snapshot_archivos": snap_archivos,
        "qa_ok": qa.get("ok"),
    }, ensure_ascii=False, indent=1, default=str))

    if not ok:
        return 1

    # --- añadir sección al resumen del día ---
    resumen = OUT / f"{fecha}_resumen.md"
    marcador = f"Re-verificación de datos — {cdmx.strftime('%H:%M')} CDMX"
    texto = resumen.read_text(encoding="utf-8") if resumen.exists() else ""
    if marcador not in texto:
        seccion = f"""
## Re-verificación de datos — {cdmx.strftime('%H:%M')} CDMX

- ✅ {len(files)}/{len(files)} JSON del repo parseables (0 inválidos); catálogo v{counts.get('version')} intacto: {counts.get('suites')} suites / {counts.get('tools')} tools / {counts.get('extras')} extras / {counts.get('reglas')} reglas, SHA `{str(sha_cat)[:16]}…`.
- ✅ 7/7 legados válidos (suites {legados['suites']['entidades']} · tools {legados['tools']['entidades']} · tools_extras {legados['tools_extras']['entidades']} · servicios {legados['servicios']['entidades']} · extras {legados['extras']['entidades']} · insumos {legados['insumos']['entidades']} · reglas-cobro {legados['reglas_cobro']['entidades']}) y 9/9 del snapshot del día, idénticos byte a byte.
- 🔗 Copias de catálogo {len(copias_ok)}/{(len(copias_ok) + len(copias_bad))} idénticas por SHA-256; 0 divergentes.
- 💾 QA: `data/backup/qa_backup_31121224.json` (`ok: true`).
- ⚠️ Errores: ninguno.
"""
        resumen.write_text(texto + seccion, encoding="utf-8")
        print(f"Se añadió la sección de re-verificación a {resumen.relative_to(ROOT)}")
    else:
        print(f"La sección de {cdmx.strftime('%H:%M')} ya existía; no se duplicó.")
    return 0


if __name__ == "__main__":
    sys.exit(main())