#!/usr/bin/env python3
"""Verifica la presentación PPA y los recuentos de JSON (29/12/2026 21:25)."""
import json
import os
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRES = ROOT / "presentaciones" / "2026-12-29_2125_madre.html"


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.unclosed = []
        self.sections = 0
        self.tables = 0

    def handle_starttag(self, tag, attrs):
        if tag == "section":
            self.sections += 1
        if tag == "table":
            self.tables += 1
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input",
                       "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in {"area", "base", "br", "col", "embed", "hr", "img", "input",
                   "link", "meta", "param", "source", "track", "wbr"}:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.unclosed.append(">" + self.stack.pop())
            if self.stack:
                self.unclosed.append("</" + self.stack.pop())
        else:
            self.unclosed.append("</" + tag)


p = P()
p.feed(PRES.read_text(encoding="utf-8"))
print("presentacion:", PRES.name, "| bytes:", PRES.stat().st_size)
print("secciones:", p.sections, "| tablas:", p.tables, "| tags abiertos/invalidos:", len(p.unclosed))
print("titulo ok:", "PPA Audit Report — Hubie Madre" in PRES.read_text(encoding="utf-8"))

total = 0
producto = 0
backup = 0
qa = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git"}]
    for fn in filenames:
        if fn.endswith(".json"):
            total += 1
            fp = Path(dirpath) / fn
            if "backup" in fp.parts:
                backup += 1
            elif fn.startswith("qa_") or fn.startswith("verificacion"):
                qa += 1
            else:
                producto += 1
print("json total:", total, "| producto:", producto, "| backup:", backup, "| qa/verificacion:", qa)
print("archivos de producto:")
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git"}]
    for fn in filenames:
        if not fn.endswith(".json"):
            continue
        fp = Path(dirpath) / fn
        if "backup" in fp.parts:
            continue
        try:
            json.loads(fp.read_text(encoding="utf-8"))
            ok = "OK"
        except Exception as e:
            ok = "FAIL " + str(e)
        print(f"  {ok:12} {fp.relative_to(ROOT)}")