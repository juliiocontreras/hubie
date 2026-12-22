#!/usr/bin/env python3
"""Inspecciona paneles/navegación reales de las páginas."""
import re, os, json

ROOT = "C:/Users/julii/hubie"

def text(s):
    t = re.sub(r"<script[\s\S]*?</script>", " ", s, flags=re.I)
    t = re.sub(r"<style[\s\S]*?</style>", " ", t, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return " ".join(t.split())

for f in ["madre/app.html", "app/index.html"]:
    p = os.path.join(ROOT, f)
    s = open(p, encoding="utf-8", errors="replace").read()
    print("=====", f, len(s))
    # navegación
    navs = re.findall(r"<nav[\s\S]*?</nav>", s, re.I)
    for n in navs[:2]:
        print("NAV:", text(n)[:1500])
    # vistas
    vistas = sorted(set(re.findall(r'data-(?:view|page|screen|tab)=["\']([a-z0-9-]+)', s, re.I)))
    print("data-view/page:", vistas[:40])
    ids = sorted(set(re.findall(r'id="([a-z0-9][a-z0-9-]{2,})"', s)))
    print("ids:", ids[:80])
    print("scripts externos:", re.findall(r'<script[^>]*\bsrc=["\']([^"\']+)', s, re.I))