import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE = {"node_modules", ".git", "__pycache__", ".pytest_cache"}

print("=== Búsqueda de template/index.html y panel/index.html ===")
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUDE]
    for f in fn:
        if f == "index.html" and dp.rsplit(os.sep, 1)[-1] in ("template", "panel"):
            print(Path(dp) / f)

print("\n=== Imágenes ===")
rows = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUDE]
    for f in fn:
        p = Path(dp) / f
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"):
            try:
                size = p.stat().st_size
            except OSError:
                continue
            rows.append((size, str(p.relative_to(ROOT))))
rows.sort(reverse=True)
for size, rel in rows[:25]:
    print(f"{size/1024:9.1f} KB  {rel}")
print(f"\ntotal imágenes: {len(rows)} | bytes: {sum(r[0] for r in rows):,}")

print("\n=== loading=lazy / dimensiones en HTML ===")
import re
lazy = no_dim = 0
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUDE]
    for f in fn:
        if not f.lower().endswith(".html"):
            continue
        p = Path(dp) / f
        if str(p.relative_to(ROOT)).startswith("presentaciones"):
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"<img\b[^>]*>", text, re.I):
            tag = m.group(0)
            if 'loading="lazy"' in tag.lower():
                lazy += 1
            if "width=" not in tag or "height=" not in tag:
                no_dim += 1
print(f"img con loading=lazy: {lazy} | img sin width/height: {no_dim}")
