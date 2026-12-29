#!/usr/bin/env python3
"""Busca uso de compatibilidad en el código y estado de un servidor local."""
import os
import re

ROOT = "C:/Users/julii/hubie"
hits = []
for base, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__", ".pytest_cache", "presentaciones")]
    for fn in files:
        if not fn.endswith((".js", ".mjs", ".html", ".json", ".css")):
            continue
        p = os.path.join(base, fn)
        try:
            s = open(p, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        for m in re.finditer(r"compatibilidad", s, re.I):
            line = s.count("\n", 0, m.start()) + 1
            hits.append(f"{os.path.relpath(p, ROOT)}:{line}")
print("hits compatibilidad:", len(hits))
for h in hits[:30]:
    print(h)