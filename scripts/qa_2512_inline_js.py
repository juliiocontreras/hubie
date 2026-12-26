#!/usr/bin/env python3
"""QA 25/12: sintaxis del JS inline en las páginas principales (madre/app.html, app/index.html, index.html)."""
import os, re, subprocess, tempfile, sys

ROOT = "C:/Users/julii/hubie"
FILES = ["madre/app.html", "app/index.html", "index.html", "cotizacion.html", "precios.html", "portal.html"]
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
NON_JS = re.compile(r"type\s*=\s*[\"'](?:application/(?:ld\+)?json|text/(?:template|plain)|importmap)[\"']", re.I)

def inline_scripts(html):
    out = []
    for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S | re.I):
        if NON_JS.search(m.group(0)):
            continue
        out.append(m.group(1))
    return out

total = 0
bad = 0
for rel in FILES:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print("NO EXISTE:", rel); continue
    html = open(p, encoding="utf-8", errors="replace").read()
    # balance de tags básico (respeta autocierre <tag/> de SVG)
    stack, errs = [], []
    for m in re.finditer(r"<(/?)(\w+)([^>]*?)(/?)>", html, re.S):
        close, tag, attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4) == "/"
        if tag in VOID:
            continue
        pos = (html[:m.start()].count("\n") + 1, m.start())
        if close:
            if stack and stack[-1][0] == tag:
                stack.pop()
            else:
                # busca match previo
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == tag:
                        for t, p2 in stack[i+1:]:
                            errs.append(f"queda <{t}> abierto al cerrar </{tag}> línea {p2[0]}")
                        del stack[i:]
                        break
                else:
                    errs.append(f"</{tag}> inesperado línea {pos[0]}")
        elif selfclose:
            continue
        else:
            stack.append((tag, pos))
    for t, p2 in stack:
        errs.append(f"<{t}> sin cerrar línea {p2[0]}")
    print(f"{rel}: tags={len(errs) == 0} problemas={errs[:5]}")
    for i, js in enumerate(inline_scripts(html), 1):
        total += 1
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js); tmp = tf.name
        try:
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        finally:
            os.unlink(tmp)
        if r.returncode != 0:
            bad += 1
            print(f"  JS inline #{i} ERROR: {r.stderr.strip().splitlines()[0][:200]}")
print(f"scripts inline revisados: {total} | errores: {bad}")
sys.exit(1 if bad else 0)