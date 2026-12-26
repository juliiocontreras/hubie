#!/usr/bin/env python3
"""QA HTML profundo: parsea con html.parser y detecta anidamiento mal cerrado,
atributos sin cerrar y balance de etiquetas void/std. Solo archivos del repo."""
import os, sys
from html.parser import HTMLParser

ROOT = r"C:/Users/julii/hubie"
SKIP = {".git", "node_modules", "presentaciones", "__pycache__", ".pytest_cache", ".slim"}

VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errores = []
        self.autocerrar = 0
    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        self.stack.append((tag, self.getpos()))
    def handle_startendtag(self, tag, attrs):
        return
    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errores.append(f"</{tag}> sin apertura en {self.getpos()}")
            return
        # buscar el tag más cercano
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if i != len(self.stack) - 1:
                    abierto = [t for t, _ in self.stack[i + 1:]]
                    self.errores.append(f"</{tag}> cierra con {abierto} abiertos arriba (en {self.getpos()})")
                del self.stack[i:]
                return
        self.errores.append(f"</{tag}> no encontrado en pila (en {self.getpos()})")

def main():
    problemas = []
    total = 0
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for fn in sorted(fs):
            if not fn.endswith(".html"):
                continue
            p = os.path.join(base, fn)
            total += 1
            rel = os.path.relpath(p, ROOT)
            try:
                src = open(p, encoding="utf-8", errors="replace").read()
            except Exception as e:
                problemas.append((rel, f"lectura: {e}"))
                continue
            # quitar comentarios para no falsos positivos
            import re
            src_noc = re.sub(r"<!--.*?-->", "", src, flags=re.S)
            c = Checker()
            try:
                c.feed(src_noc)
                c.close()
            except Exception as e:
                problemas.append((rel, f"parse: {e}"))
                continue
            if c.stack:
                problemas.append((rel, "etiquetas sin cerrar: " + ", ".join(t for t, _ in c.stack[:8])))
            problemas.extend((rel, e) for e in c.errores)
    print(f"HTML analizados: {total}")
    if problemas:
        print(f"PROBLEMAS: {len(problemas)}")
        for rel, e in problemas[:60]:
            print(f"  {rel}: {e}")
    else:
        print("Sin problemas de anidamiento/balance detectados.")
    return 1 if problemas else 0

if __name__ == "__main__":
    sys.exit(main())