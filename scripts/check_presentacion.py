#!/usr/bin/env python3
"""Comprobación rápida de la presentación PPA: estructura HTML y contenido clave."""
from html.parser import HTMLParser
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "presentaciones/2026-12-28_1915_madre.html"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []
        self.text = []
        self.in_title = False
        self.title = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"</option>sin apertura: {tag}")
            return
        if self.stack[-1] == tag:
            self.stack.pop()
        else:
            if tag in self.stack:
                while self.stack and self.stack[-1] != tag:
                    self.errors.append(f"</option>cerrado antes: {self.stack.pop()}")
                if self.stack:
                    self.stack.pop()
            else:
                self.errors.append(f"</option>desconocido: {tag}")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        self.text.append(data)


c = Checker()
c.feed(open(PATH, encoding="utf-8").read())
for t in c.stack:
    c.errors.append(f"</option>sin cerrar: {t}")
text = " ".join("".join(c.text).split())
generic = len(sys.argv) > 2 and sys.argv[2] == "--generic"
required = [
    "PPA Audit Report",
    "Problemas encontrados",
    "Optimizaciones realizadas",
    "Opciones de despliegue",
    "555/555",
    "42/42",
    "113/113",
    "144/144",
    "9/9",
    "feature/ppa-2026-12-29",
] if generic else [
    "PPA Audit Report — Hubie Madre",
    "Falso positivo en el validador de datos",
    "GLOBALES = {\"core\", \"base\"}",
    "555/555",
    "42/42",
    "113/113",
    "135/135",
    "9/9",
    "Opciones de despliegue",
    "feature/ppa-2026-12-28",
]
missing = [r for r in required if r not in text]
print("titulo:", c.title.strip())
print("secciones:", text.lower().count("problemas encontrados"), "problemas /", text.lower().count("optimizaciones realizadas"), "optimizaciones /", text.lower().count("opciones de despliegue"), "opciones")
print("etiquetas sin cerrar:", len(c.errors))
for e in c.errors[:10]:
    print(" -", e)
print("contenido clave ausente:", missing if missing else "none")
print("longitud texto:", len(text))
sys.exit(1 if (c.errors or missing) else 0)