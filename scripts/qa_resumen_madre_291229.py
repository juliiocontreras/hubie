#!/usr/bin/env python3
"""Resumen del E2E de Madre (29/12/2026 21:20)."""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "/c/Users/julii/AppData/Local/hermes/cache/scratch/madre_e2e.json"
d = json.load(open(path, encoding="utf-8"))
print("ok:", d.get("ok"))
checks = d.get("checks", [])
print("checks:", len(checks), "| fallos:", len([c for c in checks if not c.get("ok")]))
for c in checks:
    if not c.get("ok"):
        print("FALLO:", c.get("name"), c.get("extra", ""))
print("errores de consola/page:", d.get("errors", [])[:5])
print("catalogo suites/toolInputs:", d.get("catalog", {}).get("suites"), "/", d.get("catalog", {}).get("toolInputs"))
print("auditoria filas:", d.get("audit", {}).get("rows"))
print("empresas filas:", d.get("companies", {}).get("rows"))
print("cobros:", d.get("billing", {}).get("summary"), "| filas:", d.get("billing", {}).get("rows"))
print("notificaciones:", d.get("notifications", {}).get("pill"), "| hijos:", d.get("notifications", {}).get("children"))