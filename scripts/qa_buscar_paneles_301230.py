import os, re

ROOT = r"C:/Users/julii/hubie"
kw = ["cotizador", "insumos", "actualizaciones", "exportaciones", "marketplace", "analítica", "analytics", "config", "billing", "dashboard", "empresas"]
hits = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "data/backup")]
    for f in filenames:
        if not f.endswith((".html", ".js", ".mjs")):
            continue
        p = os.path.join(dirpath, f)
        try:
            txt = open(p, encoding="utf-8-sig", errors="ignore").read().lower()
        except Exception:
            continue
        found = [k for k in kw if k in txt]
        if len(found) >= 7:
            hits.append((len(found), os.path.relpath(p, ROOT), found))
hits.sort(reverse=True)
for n, p, found in hits[:20]:
    print(n, p, found)