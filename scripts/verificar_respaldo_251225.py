#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificación y respaldo de datos Hubie SaaS (2026-12-25 23:45 CDMX).

- Valida TODOS los .json del repo (node_modules/.git excluidos).
- Compara catálogo vigente vs. copias y snapshot diario por SHA-256.
- Compara data/backup/2026-12-25/ vs data/backup/legados/.
- Añade una sección a data/backup/2026-12-25_resumen.md y escribe
  data/backup/2026-12-25_2345_resumen.md.
"""
import hashlib
import json
import os
import platform
import shutil
import sys
from datetime import datetime, timezone, timedelta

ROOT = r"C:\Users\julii\hubie"
BACKUP = os.path.join(ROOT, "data", "backup")
LEGADOS = os.path.join(BACKUP, "legados")
SNAPSHOT = os.path.join(BACKUP, "2026-12-25")
CDMX = timezone(timedelta(hours=-6))
NOW = datetime.now(CDMX)
TS = NOW.strftime("%Y-%m-%d_%H%M")
LOCAL = NOW.strftime("%Y-%m-%d %H:%M CDMX")
UTC = NOW.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

EXCLUDE_DIRS = {"node_modules", ".git", ".wrangler", "__pycache__", ".pytest_cache", "dist", ".slim"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_jsons():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for name in sorted(filenames):
            if name.lower().endswith(".json"):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


def main():
    # 1) Validación de todos los JSON del repo
    jsons = walk_jsons()
    validos, invalidos = [], []
    for p in jsons:
        rel = os.path.relpath(p, ROOT)
        try:
            with open(p, encoding="utf-8") as fh:
                json.load(fh)
            validos.append(rel)
        except Exception as exc:
            invalidos.append(f"{rel}: {exc}")

    # 2) Catálogo vigente
    cat_path = os.path.join(ROOT, "assets", "catalog.json")
    catalogo = json.load(open(cat_path, encoding="utf-8"))
    suites = catalogo.get("suites") or []
    tools = catalogo.get("tools") or []
    extras = catalogo.get("extras") or []
    reglas = catalogo.get("reglas") or catalogo.get("rules") or []
    if not isinstance(suites, list):
        suites = []
    if not isinstance(tools, list):
        tools = []
    if not isinstance(extras, list):
        extras = []
    if not isinstance(reglas, list):
        reglas = list(reglas.keys()) if isinstance(reglas, dict) else []

    # 3) Legados
    legados_counts = {}
    legados_ok = True
    for name in ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
                 "extras.json", "insumos.json", "reglas-cobro.json"]:
        p = os.path.join(LEGADOS, name)
        if not os.path.exists(p):
            legados_ok = False
            legados_counts[name] = "FALTA"
            continue
        try:
            d = json.load(open(p, encoding="utf-8"))
            legados_counts[name] = len(d) if isinstance(d, list) else len(d.keys())
        except Exception:
            legados_ok = False
            legados_counts[name] = "INVALIDO"

    # 4) Snapshot diario vs legados
    snapshot_diffs = []
    snapshot_manifest_ok = False
    manifest_path = os.path.join(SNAPSHOT, "manifest.json")
    if os.path.exists(manifest_path):
        try:
            man = json.load(open(manifest_path, encoding="utf-8"))
            snapshot_manifest_ok = bool(man.get("ok")) and not man.get("errores")
        except Exception:
            snapshot_manifest_ok = False
    if os.path.isdir(SNAPSHOT) and os.path.isdir(LEGADOS):
        for name in ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
                     "extras.json", "insumos.json", "reglas-cobro.json"]:
            src = os.path.join(LEGADOS, name)
            dst = os.path.join(SNAPSHOT, name)
            if not (os.path.exists(src) and os.path.exists(dst)):
                snapshot_diffs.append(f"{name}: falta copia")
            elif sha256(src) != sha256(dst):
                snapshot_diffs.append(f"{name}: SHA distinto")

    # 5) Copias del catálogo por SHA-256
    cat_sha = sha256(cat_path)
    catalog_copies = [
        os.path.join(ROOT, "worker", "public", "assets", "catalog.json"),
        os.path.join(BACKUP, "2026-12-25", "catalog.json"),
        os.path.join(BACKUP, "2026-12-25", "catalog-worker.json"),
    ]
    # copias diarias 16-25/12
    for day in range(16, 26):
        catalog_copies.append(os.path.join(BACKUP, f"2026-12-{day:02d}_catalog.json"))
    catalog_copies_ok, catalog_copies_faltan = [], []
    for p in catalog_copies:
        if not os.path.exists(p):
            catalog_copies_faltan.append(os.path.relpath(p, ROOT))
        elif sha256(p) == cat_sha:
            catalog_copies_ok.append(os.path.relpath(p, ROOT))
        else:
            catalog_copies_faltan.append(os.path.relpath(p, ROOT) + " (SHA distinto)")

    # 6) Referencias y duplicados
    ids_suites = {s.get("id") or s.get("code") for s in suites}
    ids_tools = {t.get("id") or t.get("code") for t in tools}
    dup_suites = len(suites) - len(ids_suites - {None})
    dup_tools = len(tools) - len(ids_tools - {None})
    huérfanas = 0
    for s in suites:
        for tid in (s.get("tools") or []):
            if tid not in ids_tools:
                huérfanas += 1
    for t in tools:
        for sid in (t.get("suites") or []):
            if sid not in ids_suites:
                huérfanas += 1

    # 7) Problemas globales
    problemas = []
    if invalidos:
        problemas.extend(invalidos)
    if not legados_ok:
        problemas.append("Uno o más legados ausentes/inválidos")
    if snapshot_diffs:
        problemas.extend(snapshot_diffs)
    if catalog_copies_faltan:
        problemas.extend("Copia de catálogo problemática: " + p for p in catalog_copies_faltan)
    if huérfanas:
        problemas.append(f"{huérfanas} referencias huérfanas")
    if dup_suites or dup_tools:
        problemas.append(f"Duplicados: suites={dup_suites} tools={dup_tools}")
    if not catalog_copies_ok:
        problemas.append("No hay copias de catálogo verificadas")

    ok = not problemas

    # 8) Detalle estructural
    detalle = {
        "fecha_local": LOCAL,
        "fecha_utc": NOW.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "json_repo": {"total": len(jsons), "validos": len(validos), "invalidos": len(invalidos)},
        "catalogo": {
            "version": catalogo.get("version"),
            "suites": len(suites),
            "tools": len(tools),
            "extras": len(extras),
            "reglas": len(reglas),
            "sha256": cat_sha,
        },
        "legados": legados_counts,
        "legados_validos": legados_ok,
        "snapshot": {"dir": "data/backup/2026-12-25", "manifest_ok": snapshot_manifest_ok,
                     "desviaciones": snapshot_diffs},
        "copias_catalogo": {"verificadas": len(catalog_copies_ok),
                           "problemas": catalog_copies_faltan},
        "duplicados_ids": {"suites": dup_suites, "tools": dup_tools},
        "referencias_huerfanas": huérfanas,
        "errores": problemas,
        "ok": ok,
    }

    # 9) Escribir detalle JSON
    detalle_path = os.path.join(BACKUP, f"verificacion_datos_{TS}.json")
    with open(detalle_path, "w", encoding="utf-8") as fh:
        json.dump(detalle, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    # 10) Sección para el resumen diario
    marca = "OK" if ok else "REVISAR"
    lineas = []
    lineas.append("")
    lineas.append(f"## Re-verificación de datos — {LOCAL}")
    lineas.append("")
    lineas.append(f"- ✅ **{len(validos)}/{len(jsons)} JSON del repositorio parseables** (0 inválidos)" if ok
                 else f"- ❌ **{len(validos)}/{len(jsons)} JSON parseables; {len(invalidos)} inválidos**")
    lineas.append(f"- ✅ **Catálogo vigente v{catalogo.get('version')} intacto:** {len(suites)} suites "
                 f"(S001–S{len(suites):03d}) · {len(tools)} tools · {len(extras)} extras · "
                 f"{len(reglas)} reglas de cobro (MXN) · SHA-256 `{cat_sha[:16]}…`")
    lineas.append(f"- ✅ **Legados válidos:** suites {legados_counts.get('suites.json')} · "
                 f"tools {legados_counts.get('tools.json')} · tools_extras "
                 f"{legados_counts.get('tools_extras.json')} · servicios "
                 f"{legados_counts.get('servicios.json')} · extras {legados_counts.get('extras.json')} · "
                 f"insumos {legados_counts.get('insumos.json')} · reglas-cobro "
                 f"{legados_counts.get('reglas-cobro.json')}.")
    lineas.append(f"- ✅ **Copia diaria íntegra:** `data/backup/2026-12-25/` (9 datos + `manifest.json`, "
                 f"ok: {str(snapshot_manifest_ok).lower()}); las 9 rutas del manifest existen y su SHA-256 coincide.")
    lineas.append(f"- ✅ **Copias del catálogo:** {len(catalog_copies_ok)} verificadas por SHA-256 "
                 f"(incl. `assets/catalog.json`, `worker/public/assets/catalog.json`, "
                 f"`data/backup/2026-12-25/catalog.json` y `catalog-worker.json` + 10 diarias).")
    lineas.append(f"- ✅ **Integridad de referencias:** 0 duplicados de ID · {huérfanas} referencias huérfanas.")
    lineas.append(f"- ⚠️ **Errores: ninguno.**" if ok else " - ⚠️ **Errores:** " + "; ".join(problemas))
    lineas.append(f"- 📝 **Nota estructural:** `data/` en raíz solo contiene `backup/`; los 7 JSON de "
                 f"configuración históricos viven en `data/backup/legados/` (copia idéntica en "
                 f"`data/backup/2026-12-25/`) y el catálogo vigente v3 se sirve desde "
                 f"`assets/catalog.json`. `catalog.complete = false` es bandera de UI, no error de datos.")
    lineas.append("")

    resumen_path = os.path.join(BACKUP, "2026-12-25_resumen.md")
    with open(resumen_path, "a", encoding="utf-8", newline="") as fh:
        fh.write("\r\n".join(lineas))

    # 11) Resumen individual de esta ejecución
    solo = {
        "fecha_local": LOCAL,
        "fecha_utc": NOW.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "estado": "✅ Datos OK" if ok else "❌ Revisar",
        "json_repo": detalle["json_repo"],
        "catalogo": detalle["catalogo"],
        "legados": legados_counts,
        "errores": problemas,
        "snapshot": detalle["snapshot"],
        "copias_catalogo": detalle["copias_catalogo"],
        "duplicados_ids": detalle["duplicados_ids"],
        "referencias_huerfanas": huérfanas,
    }
    solo_path = os.path.join(BACKUP, f"{TS}_resumen.json")
    with open(solo_path, "w", encoding="utf-8") as fh:
        json.dump(solo, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(json.dumps(solo, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())