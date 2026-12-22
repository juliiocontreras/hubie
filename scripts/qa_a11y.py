#!/usr/bin/env python3
"""QA accesibilidad/estructura: lang, viewport, title, imágenes sin alt, campos sin label."""
import os, re, json

ROOT = "C:/Users/julii/hubie"
SKIP = {".git", "node_modules", "presentaciones", "__pycache__", ".pytest_cache"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

def walk_html():
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for fn in fs:
            if fn.endswith(".html"):
                yield os.path.join(base, fn)

out = []
for p in sorted(walk_html()):
    s = open(p, encoding="utf-8", errors="replace").read()
    probs = []
    if not re.search(r"<html[^>]+\blang=[\"']", s, re.I):
        probs.append("sin lang en <html>")
    if not re.search(r'name=["\']viewport["\']', s, re.I):
        probs.append("sin meta viewport")
    if not re.search(r"<title>\s*\S", s, re.I):
        probs.append("sin <title> con texto")
    # imágenes sin alt (solo <img> con src)
    for m in re.finditer(r"<img\b([^>]*)>", s, re.I):
        attrs = m.group(1)
        if "alt=" not in attrs.lower():
            probs.append("<img> sin alt: %s" % re.sub(r"\s+", " ", attrs)[:90])
    # inputs sin label/aria-label asociado
    for m in re.finditer(r"<(input|select|textarea)\b([^>]*)>", s, re.I):
        attrs = m.group(2)
        if re.search(r"type=[\"']?hidden", attrs, re.I):
            continue
        if re.search(r"(aria-label|label|aria-labelledby)=", attrs, re.I):
            continue
        # ¿hay un <label for=...> que apunta a este id?
        idm = re.search(r"\bid=[\"']([^\"']+)[\"']", attrs, re.I)
        if idm and re.search(r"<label[^>]+for=[\"']%s[\"']" % re.escape(idm.group(1)), s, re.I):
            continue
        probs.append("campo sin label/aria-label: <%s%s>" % (m.group(1).lower(), re.sub(r"\s+", " ", attrs)[:70]))
    out.append({"archivo": os.path.relpath(p, ROOT), "problemas": probs})

con = [o for o in out if o["problemas"]]
print(json.dumps({"archivos": len(out), "con_problemas": len(con), "detalle": con}, ensure_ascii=False, indent=2))
