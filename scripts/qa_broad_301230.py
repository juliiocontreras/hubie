import os, sys, subprocess, tempfile, shutil
sys.path.insert(0, os.path.dirname(__file__))
import qa_front_301230 as q

ROOT = q.ROOT
skip_dirs = {"node_modules", ".git", ".wrangler", "backup", "presentaciones", "legados"}
html_files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in skip_dirs]
    for f in filenames:
        if f.endswith(".html"):
            html_files.append(os.path.join(dirpath, f))

total = 0
print("HTML revisados:", len(html_files))
for p in sorted(html_files):
    r = q.check_html(p)
    issues = []
    if r["errors"]:
        issues.append(f"anidamiento {len(r['errors'])}")
    if r["unclosed"]:
        issues.append(f"sin cerrar {len(r['unclosed'])}")
    if r["dups"]:
        issues.append(f"ids dup {len(r['dups'])}")
    for i, (typ, code) in enumerate(r["scripts"]):
        if typ == "text/css" or "json" in typ.lower() or not code.strip():
            continue
        ok, err = q.check_js_syntax(code, f"inline_{i}", "module" in typ)
        if not ok:
            issues.append(f"js inline {i}")
            print(f"   {os.path.relpath(p, ROOT)} inline {i}: {err.splitlines()[1:4] if err else '?'}")
    if issues:
        total += len(issues)
        print(f"\n{os.path.relpath(p, ROOT)}: {', '.join(issues)}")
        for e in r["errors"][:5]:
            print("   ", e)
        for tag, pos in r["unclosed"][:5]:
            print("    unclosed", tag, pos)
        for k in list(r["dups"])[:5]:
            print("    dup id", k, r["dups"][k])

print("\nJS syntax (assets + src + platform + worker):")
js_files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git", ".wrangler"}]
    for f in filenames:
        if f.endswith((".js", ".mjs")) and not f.endswith(".min.js"):
            js_files.append(os.path.join(dirpath, f))
bad = 0
for p in sorted(js_files):
    code = open(p, encoding="utf-8-sig").read()
    ok, err = q.check_js_syntax(code, os.path.basename(p), p.endswith(".mjs"))
    if not ok:
        bad += 1
        print("FALTA:", os.path.relpath(p, ROOT), "|", err.splitlines()[0] if err else "?")
print("JS revisados:", len(js_files), "fallos:", bad)
total += bad
print("\nTOTAL problemas:", total)