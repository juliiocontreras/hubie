#!/usr/bin/env python3
"""Verificación independiente del respaldo de datos de 2026-12-30."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
FECHA = "2026-12-30"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    problemas = []
    snap = OUT / FECHA
    if not snap.is_dir():
        print("FALTA el snapshot", snap)
        return 1
    esperados = {"suites.json", "tools.json", "tools_extras.json", "servicios.json",
                 "extras.json", "insumos.json", "reglas-cobro.json",
                 "catalog.json", "catalog-worker.json"}
    presentes = {p.name for p in snap.glob("*.json")}
    if presentes != esperados:
        problemas.append(f"snapshot incompleto: faltan {sorted(esperados - presentes)} / sobran {sorted(presentes - esperados)}")

    legados = {"suites.json", "tools.json", "tools_extras.json", "servicios.json",
               "extras.json", "insumos.json", "reglas-cobro.json"}
    for fn in sorted(legados):
        a = OUT / "legados" / fn
        b = snap / fn
        if not a.exists():
            problemas.append(f"legado faltante: {fn}")
        elif not b.exists():
            problemas.append(f"snapshot sin copia: {fn}")
        elif sha(a) != sha(b):
            problemas.append(f"snapshot divergente: {fn}")

    cat = ROOT / "assets" / "catalog.json"
    wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
    for nombre, origen in (("catalog.json", cat), ("catalog-worker.json", wcat)):
        b = snap / nombre
        if not b.exists():
            problemas.append(f"snapshot sin {nombre}")
        elif sha(origen) != sha(b):
            problemas.append(f"catálogo del snapshot divergente: {nombre}")

    # parseabilidad de todo el snapshot y del resumen
    for p in sorted(snap.glob("*.json")):
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            problemas.append(f"JSON inválido en snapshot: {p.name} ({e})")
    try:
        json.loads((OUT / "qa_backup_301230.json").read_text(encoding="utf-8"))
    except Exception as e:
        problemas.append(f"JSON inválido en reporte QA: {e}")

    # estructura del catálogo vigente
    doc = json.loads(cat.read_text(encoding="utf-8"))
    print(json.dumps({
        "snapshot": str(snap.relative_to(ROOT)),
        "archivos": len(list(snap.glob("*.json"))),
        "catalogo": {"version": doc.get("version"), "suites": len(doc.get("suites", [])),
                     "tools": len(doc.get("tools", [])), "extras": len(doc.get("extras", [])),
                     "reglas": len(doc.get("rules", {}))},
        "problemas": problemas,
        "ok": not problemas,
    }, ensure_ascii=False, indent=1))
    return 0 if not problemas else 1


if __name__ == "__main__":
    sys.exit(main())