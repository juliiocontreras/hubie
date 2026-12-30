import os, re, json
from html.parser import HTMLParser

ROOT = "C:/Users/julii/hubie"
rep = os.path.join(ROOT, "presentaciones", "2026-12-30_0135_madre.html")
txt = open(rep, encoding="utf-8").read()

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

p = P()
p.feed(txt)
print("REPORT_BYTES", len(txt))
print("UNCLOSED", [t for t, _ in p.stack])
print("TAG_ERRORS", p.errors[:5])

ids = re.findall(r"\bid=[\"']([^\"']+)[\"']", txt)
print("IDS", len(ids))

# conteo de checks E2E ya obtenido por ejecución previa
