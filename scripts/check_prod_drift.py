#!/usr/bin/env python3
"""Desfase de despliegue: assets no-HTML de producción vs repo.

El HTML se sirve con enhanceHtml (inyecta scripts), así que su hash nunca
coincide; se comparan solo assets estáticos que se entregan byte a byte
(service workers, consolas y catálogo).

Uso:  python3 scripts/check_prod_drift.py
Salida: 0 si producción coincide con el repo, 1 si hay desfase o fallo de red.
"""
import json
import os
import sys
import urllib.request

API = "https://hubie-api.juliiocontreras.workers.dev/"
ASSETS = ["madre/sw.js", "app/sw.js", "assets/admin-console.js",
         "assets/app-console.js", "assets/catalog.json"]


def same(rel_, local_bytes, remote_bytes):
    """JSON se compara por contenido (el Worker puede reescribir el formato)."""
    if rel_.endswith(".json"):
        try:
            return json.loads(local_bytes) == json.loads(remote_bytes)
        except Exception:
            return False
    return local_bytes == remote_bytes


def main():
    drift, errors = [], []
    for rel_ in ASSETS:
        local = os.path.join("worker/public", rel_)
        if not os.path.isfile(local):
            errors.append(rel_ + " (no existe en el repo)")
            continue
        try:
            with open(local, "rb") as fh:
                local_bytes = fh.read()
            req = urllib.request.Request(API + rel_, headers={"user-agent": "hubie-prod-check/1.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                remote_bytes = r.read()
            if not same(rel_, local_bytes, remote_bytes):
                drift.append(rel_)
        except Exception as exc:
            errors.append(rel_ + " (sin respuesta: " + str(exc)[:60] + ")")
    for item in errors:
        print("[ERROR] " + item)
    for item in drift:
        print("[WARN] producción desactualizada: " + item)
    if drift or errors:
        print(f"RESULTADO: {len(drift)} desfase(s), {len(errors)} error(es)")
        return 1
    print("RESULTADO: producción al día con el repo (assets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())