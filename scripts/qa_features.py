#!/usr/bin/env python3
"""Busca las funcionalidades de la spec antigua en el código actual."""
import os, re

ROOT = "C:/Users/julii/hubie"
TERM = ["cotizador", "cotización", "marketplace", "marketing", "insumos", "actualizaciones", "exportaciones", "analytics"]

def scan(path):
    try:
        s = open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return []
    return [(t, len(re.findall(t, s, re.I))) for t in TERM if re.search(t, s, re.I)]

print("=== madre/app.html ===")
for t, n in scan(os.path.join(ROOT, "madre/app.html")):
    print(f"  {t}: {n}")
print("=== app/index.html ===")
for t, n in scan(os.path.join(ROOT, "app/index.html")):
    print(f"  {t}: {n}")
print("=== app-console.js (definiciones de módulos) ===")
p = os.path.join(ROOT, "assets/app-console.js")
s = open(p, encoding="utf-8", errors="replace").read()
print("  longitud:", len(s))
for t in ["module", "clientes", "productos", "ventas", "marketplace", "catalog", "tools"]:
    print(f"  {t}: {len(re.findall(t, s, re.I))}")
print("  primeros 1500:\n", s[:1500])