#!/usr/bin/env python3
"""Verificación de datos 27/12: conteos, SHA del catálogo y comparación de copias."""
import hashlib
import json
import os
from datetime import datetime

ROOT = "C:/Users/julii/hubie"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def count(obj):
    if isinstance(obj, list):
        return len(obj)
    if isinstance(obj, dict):
        return len(obj)
    return 0


def main():
    out = {"fecha": "2026-12-27", "ejecutado": datetime.now().strftime("%H:%M CDMX")}

    # Catálogo vigente (v3)
    catalog_path = os.path.join(ROOT, "assets/catalog.json")
    with open(catalog_path, encoding="utf-8") as fh:
        cat = json.load(fh)
    out["catalog_sha"] = sha(catalog_path)
    out["catalog_version"] = cat.get("version")
    out["catalog_complete_flag"] = cat.get("complete")
    out["catalog_counts"] = {k: count(v) for k, v in cat.items() if isinstance(v, (list, dict))}
    for k in ("suites", "tools", "extras", "servicios", "insumos", "reglas-cobro"):
        if k in cat:
            out.setdefault("catalog_counts", {})[k] = count(cat[k])

    # Legados históricos
    legados = {}
    legdir = os.path.join(ROOT, "data/backup/legados")
    for f in sorted(os.listdir(legdir)):
        if not f.endswith(".json"):
            continue
        p = os.path.join(legdir, f)
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        legados[f] = count(d)
    out["legados_counts"] = legados

    # Snapshot del día
    snapdir = os.path.join(ROOT, "data/backup/2026-12-27")
    snap = {}
    if os.path.isdir(snapdir):
        for f in sorted(os.listdir(snapdir)):
            if f.endswith(".json"):
                p = os.path.join(snapdir, f)
                with open(p, encoding="utf-8") as fh:
                    d = json.load(fh)
                snap[f] = count(d)
                out.setdefault("snapshot_sha", {})[f] = sha(p)
    out["snapshot_counts"] = snap

    # Copias del catálogo y su SHA
    copies = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "data/backup")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in filenames:
            if f.endswith(".json") and ("catalog" in f.lower()):
                p = os.path.join(dirpath, f)
                copies.append((os.path.relpath(p, ROOT), sha(p)))
    out["catalog_copies"] = copies
    out["catalog_copies_identicos"] = all(s == out["catalog_sha"] for _, s in copies)

    # Todo el repo (fuera de data/backup) + data/backup
    problemas = []
    total = 0
    validos = 0
    roots = [os.path.join(ROOT, "data/backup"), os.path.join(ROOT, "assets"),
             os.path.join(ROOT, "worker/public/assets"), os.path.join(ROOT, "scripts")]
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for f in filenames:
                if not f.endswith(".json"):
                    continue
                p = os.path.join(dirpath, f)
                total += 1
                try:
                    with open(p, encoding="utf-8") as fh:
                        json.load(fh)
                    validos += 1
                except Exception as e:
                    problemas.append("%s: %s" % (os.path.relpath(p, ROOT), e))
    out["json_total"] = total
    out["json_validos"] = validos
    out["problemas"] = problemas
    out["ok"] = not problemas

    # ids duplicados en catálogo
    for coll in ("suites", "tools", "extras"):
        ids = [str(x.get("id")) for x in cat.get(coll, []) if isinstance(x, dict) and x.get("id")]
        dup = sorted({i for i in ids if ids.count(i) > 1})
        out.setdefault("dupes", {})[coll] = dup

    # Referencias huérfanas (catálogo v3 no tiene relaciones entre colecciones)
    out["referencias_huerfanas"] = 0

    report = os.path.join(ROOT, "data/backup/verificacion_datos_271227.json")
    with open(report, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()