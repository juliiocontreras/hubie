#!/usr/bin/env python3
"""Inspecciona navegación y vistas de app/index.html (App cliente)."""
import re, os, html as H

ROOT = "C:/Users/julii/hubie"
p = os.path.join(ROOT, "app/index.html")
s = open(p, encoding="utf-8").read()
print("bytes", len(s))
for n in re.findall(r"<nav[\s\S]*?</nav>", s, re.I)[:4]:
    t = re.sub(r"<[^>]+>", " ", n)
    print("NAV:", " ".join(H.unescape(t).split())[:1000])
    print()
print("data-view/page/screen/module:", sorted(set(re.findall(r'data-(?:view|page|screen|module)=["\']([a-z0-9-]+)', s, re.I))))
print("data-nav:", sorted(set(re.findall(r'data-nav=["\']([a-z0-9-]+)', s, re.I)))[:40])
print("scripts externos:", re.findall(r'<script[^>]*\bsrc=["\']([^"\']+)', s, re.I))
print("vistas view-:", sorted(set(re.findall(r'id="view-([a-z0-9-]+)"', s, re.I))))