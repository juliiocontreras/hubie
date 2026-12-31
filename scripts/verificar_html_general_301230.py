import os, re, sys
from html.parser import HTMLParser

ROOT = "C:/Users/julii/hubie"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"sobrante </{tag}> en {self.getpos()}")
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            self.errors.append(f"desalineado </{tag}> en {self.getpos()} (tope {self.stack[-1][0]})")


FILES = ["madre/app.html", "index.html", "admin.html", "portal.html", "suite.html",
         "precios.html", "productos.html", "servicios.html", "tools.html", "shop.html",
         "contacto.html", "cotizacion.html", "gestion-recursos-saltillo.html",
         "ia-para-empresas.html", "invitacion.html", "marca.html",
         "odoo-multitenant.html", "odoo-saltillo.html", "admin.mjs", "server.mjs",
         "auth.mjs", "database.mjs", "tenant.mjs", "google-oidc.mjs", "admin.mjs"]

for rel in FILES:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print(f"[no existe] {rel}")
        continue
    txt = open(p, encoding="utf-8", errors="replace").read()
    parser = P()
    parser.feed(txt)
    unclosed = [t for t, _ in parser.stack]
    ids = re.findall(r'\bid=["\']([^"\']+)["\']', txt)
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    scripts = re.findall(r'<script[^>]*src=["\']([^"\']+)["\']', txt)
    missing = [s for s in scripts if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), s)))]
    status = "OK" if not unclosed and not parser.errors else "ERROR"
    print(f"[{status}] {rel} bytes={len(txt)} unclosed={unclosed[:2]} errors={len(parser.errors)} dup_ids={len(dupes)} missing_refs={len(missing)}")
    for e in parser.errors[:2]:
        print("    ", e)
    if dupes[:2]:
        print("     dup ids:", dupes[:2])
    if missing[:2]:
        print("     missing:", missing[:2])