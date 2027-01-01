"""Chequeos de optimización reales:
1) tokens CSS --ghost/--pink/--primary: uso vs definición en todo el repo
2) referencias al logo PNG y tamaño del WebP equivalente
3) innerHTML: contexto (¿inserta datos externos?)
4) imágenes >100KB y si tienen alternativa webp/avif
Salida lista para el informe."""
import os, re, json
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SKIP = {"node_modules", ".git", "__pycache__", ".pytest_cache", ".slim", "data/backup"}

def walk():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            yield os.path.join(dp, f)

def read(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""

print("== 1) TOKENS CSS ==")
FILES = list(walk())
TOK_FILES = [p for p in FILES if p.lower().endswith((".css", ".html", ".js", ".mjs", ".webmanifest", ".json"))]
for tok in ("--ghost", "--pink", "--primary"):
    defs = [os.path.relpath(p, ROOT) for p in TOK_FILES if re.search(r"(?<![\w-])" + re.escape(tok) + r"\s*:", read(p))]
    uses = [os.path.relpath(p, ROOT) for p in TOK_FILES if re.search(r"var\(\s*" + re.escape(tok) + r"\s*\)", read(p))]
    print(f"{tok}: definiciones={len(defs)} usos var()={len(uses)}")
    if defs and not uses:
        print("   -> TOKEN MUERTO (definido, nunca usado)")
    if uses and not defs:
        print("   -> usado sin definición (riesgo visual)")

print("\n== 2) LOGO PNG ==")
png = os.path.join(ROOT, "assets/hubie-logo-official.png")
webp = os.path.join(ROOT, "assets/hubie-logo-official.webp")
if os.path.exists(png):
    print("PNG:", os.path.getsize(png), "bytes")
if os.path.exists(webp):
    print("WEBP:", os.path.getsize(webp), "bytes")
refs = []
for p in walk():
    if p.lower().endswith((".html", ".css", ".js", ".mjs", ".webmanifest", ".json")):
        if "hubie-logo-official.png" in read(p):
            refs.append(os.path.relpath(p, ROOT))
print("referencias al PNG:", len(refs))
for r in refs[:10]:
    print("  ", r)

print("\n== 3) innerHTML ==")
hits = []
for p in walk():
    if not p.lower().endswith((".js", ".mjs", ".html")):
        continue
    t = read(p)
    for m in re.finditer(r"innerHTML\s*=[^;\n]{0,160}", t, flags=re.S):
        hits.append((os.path.relpath(p, ROOT), m.group(0)[:160].replace("\n", " ")))
print("asignaciones innerHTML:", len(hits))
for f, s in hits[:15]:
    print(f"  {f}: {s}")

print("\n== 4) IMÁGENES GRANDES ==")
big = []
for p in walk():
    if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".avif")):
        sz = os.path.getsize(p)
        if sz > 120_000:
            big.append((sz, os.path.relpath(p, ROOT)))
big.sort(reverse=True)
for sz, r in big[:15]:
    print(f"  {sz:>9,}  {r}")