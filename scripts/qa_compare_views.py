#!/usr/bin/env python3
"""Compara paneles/módulos del HTML actual vs el histórico de 9bc30bf."""
import re, os

SCRATCH = "C:/Users/julii/AppData/Local/hermes/cache/scratch"

def views(s):
    return sorted(set(re.findall(r'id="view-([a-z0-9-]+)"', s, re.I))) or sorted(set(re.findall(r'data-(?:view|page|screen|module)=["\']([a-z0-9-]+)', s, re.I)))

def ids(s):
    return sorted(set(re.findall(r'id="([a-z0-9][a-z0-9-]{2,})"', s)))

pairs = [
    ("madre actual (app.html)", "C:/Users/julii/hubie/madre/app.html"),
    ("madre histórico 9bc30bf (index.html)", os.path.join(SCRATCH, "old_madre.html")),
    ("app actual (index.html)", "C:/Users/julii/hubie/app/index.html"),
    ("template histórico 9bc30bf (index.html)", os.path.join(SCRATCH, "old_template.html")),
]
for label, p in pairs:
    if not os.path.exists(p):
        print("=====", label, "NO EXISTE")
        continue
    s = open(p, encoding="utf-8", errors="replace").read()
    print("=====", label, len(s))
    print(" vistas:", views(s))
    # navegación: textos de links
    navs = re.findall(r"<nav[\s\S]*?</nav>", s, re.I)
    txt = []
    for n in navs[:3]:
        t = re.sub(r"<[^>]+>", " ", n)
        txt.append(" ".join(t.split())[:400])
    for t in txt:
        print(" NAV:", t)
    print()