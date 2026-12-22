#!/usr/bin/env python3
"""QA rutas: endpoints /api/ que peden las páginas vs rutas registradas en server.mjs."""
import os, re, json

ROOT = "C:/Users/julii/hubie"
PUB = os.path.join(ROOT, "worker", "public")
PAGES = [
    "madre/app.html",
    "worker/public/madre/app.html",
    "worker/public/app/index.html",
    "index.html",
    "worker/public/index.html",
]
server = open(os.path.join(ROOT, "server.mjs"), encoding="utf-8", errors="replace").read()

# rutas registradas: literales entre comillas que empiezan con /api/ y regexes
registered = set(re.findall(r"['\"](/api/[^'\"]*)['\"]", server))
regexes = []
for m in re.finditer(r"/\^\\\\/api/[^'\"]*", server):
    regexes.append(m.group(0))

def norm(p):
    return p.split("?")[0].rstrip("/")

def covered(path):
    p = norm(path)
    for lit in registered:
        l = norm(lit)
        if p == l or p.startswith(l.rstrip("/") + "/") or l.startswith(p.rstrip("/") + "/"):
            return True
    # patrones tipo /^\/api\/app\/([a-z0-9-]{3,63})\/...
    for rx in regexes:
        body = rx.strip("/^\\")
        parts = [x for x in body.split("\\/") if x]
        if not parts:
            continue
        head = parts[0].split("(")[0].replace("\\", "")
        if p == head or p.startswith(head + "/") or head.startswith(p.split("/")[0] + "/"):
            return True
    return False

used = set()
for rel in PAGES:
    fp = os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        continue
    s = open(fp, encoding="utf-8", errors="replace").read()
    for m in re.finditer(r"['\"`](/api/[a-zA-Z0-9/${}:_.-]+)['\"`]", s):
        used.add(norm(m.group(1)))

missing = sorted(u for u in used if not covered(u))
out = {"paginas": PAGES, "endpoints_usados": len(used),
       "literales_en_server": len(registered), "regex_en_server": len(regexes),
       "posiblemente_faltantes": missing, "ok": not missing}
print(json.dumps(out, ensure_ascii=False, indent=2))
