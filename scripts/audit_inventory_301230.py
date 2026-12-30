import os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE = {"node_modules", ".git", "__pycache__", ".pytest_cache"}
TEXT_EXT = {".html", ".js", ".mjs", ".css", ".json", ".py", ".sql", ".md", ".yml", ".txt", ".webmanifest", ".svg"}

by = defaultdict(lambda: [0, 0, 0])
total_files = total_bytes = total_lines = 0
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUDE]
    for f in fn:
        p = Path(dp) / f
        ext = p.suffix.lower() or "(sin ext)"
        if ext not in TEXT_EXT:
            continue
        try:
            b = p.stat().st_size
            t = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        n = len(t.splitlines())
        by[ext][0] += 1
        by[ext][1] += b
        by[ext][2] += n
        total_files += 1
        total_bytes += b
        total_lines += n

print(f"ARCHIVOS DE CÓDIGO: {total_files} | bytes: {total_bytes:,} ({total_bytes/1048576:.2f} MB) | líneas: {total_lines:,}")
for ext, (n, b, l) in sorted(by.items(), key=lambda x: -x[1][1]):
    print(f"  {ext:14} {n:4} archivos  {b/1024:9.1f} KB  {l:7} líneas")

for target in ["madre/app.html", "app/index.html", "index.html", "assets/admin-console.js", "assets/catalog.json"]:
    p = ROOT / target
    if p.exists():
        print(f"\n{target}: {p.stat().st_size:,} bytes | {len(p.read_text(encoding='utf-8', errors='ignore').splitlines()):,} líneas")

print("\n=== Última modificación de producción (excluye backup/presentaciones/scripts QA) ===")
rows = []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in EXCLUDE]
    for f in fn:
        p = Path(dp) / f
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if rel.startswith(("data/backup/", "presentaciones/", "scripts/")):
            continue
        if p.suffix.lower() not in TEXT_EXT:
            continue
        rows.append((p.stat().st_mtime, rel))
rows.sort(reverse=True)
for m, r in rows[:12]:
    import datetime
    print(datetime.datetime.fromtimestamp(m).strftime("%Y-%m-%d %H:%M"), r)
