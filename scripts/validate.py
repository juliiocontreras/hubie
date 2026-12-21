"""Validador de salud del repo Hubie (solo lectura).

Uso:  python3 scripts/validate.py
Cubre: JSON válido, catálogo vivo vs respaldo, estructura HTML, sintaxis JS
(inline y archivos), y drift entre repo y worker/public (despliegue).
Salida: resumen por bloque. Código de salida 1 si hay hallazgos.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import html5lib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {"node_modules", ".git", ".wrangler", "__pycache__"}
KEY_ASSETS = ["madre/app.html", "app/index.html", "index.html", "assets/admin-console.js"]


def rel(p):
    return os.path.relpath(p, ROOT)


# ---------- JSON ----------
def check_json():
    ok, fail = 0, []
    files = sorted(glob.glob(os.path.join(ROOT, "data/**/*.json"), recursive=True))
    files.append(os.path.join(ROOT, "assets/catalog.json"))
    for f in files:
        try:
            json.load(open(f, encoding="utf-8"))
            ok += 1
        except Exception as e:
            fail.append(f"{rel(f)}: {e}")
    return ok, fail, len(files)


def check_catalog_sync():
    live_p = os.path.join(ROOT, "assets/catalog.json")
    if not os.path.exists(live_p):
        return False, ["assets/catalog.json no existe"]
    live = json.load(open(live_p, encoding="utf-8"))
    backups = sorted(glob.glob(os.path.join(ROOT, "data/backup/*_catalog.json")))
    if not backups:
        return False, ["no hay respaldos de catálogo en data/backup/"]
    bak = json.load(open(backups[-1], encoding="utf-8"))
    problems = []
    for k in ("suites", "tools", "extras", "rules"):
        a = {str(i.get("id") or i.get("sku") or i.get("code")) for i in live.get(k, []) if isinstance(i, dict)}
        b = {str(i.get("id") or i.get("sku") or i.get("code")) for i in bak.get(k, []) if isinstance(i, dict)}
        if a != b:
            problems.append(
                f"{k}: live={len(a)} backup={len(b)} solo_live={sorted(a-b)[:5]} solo_backup={sorted(b-a)[:5]}"
            )
    return (not problems), problems


# ---------- HTML ----------
def check_html():
    ok, fails = 0, []
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        parts = dirpath.split(os.sep)
        if "presentaciones" in parts or "docs" in parts:
            continue  # reportes/generados: fuera del chequeo estricto
        files.extend(os.path.join(dirpath, f) for f in filenames if f.endswith(".html"))
    for p in sorted(files):
        src = open(p, encoding="utf-8", errors="replace").read()
        issues = []
        parser = html5lib.HTMLParser(strict=False)
        try:
            parser.parse(src)
        except Exception as e:
            issues.append(f"parseo: {e}")
        for data, etype, pos in parser.errors:
            line = pos[0] if isinstance(pos, tuple) and len(pos) > 0 else "?"
            issues.append(f"L{line} {etype}: {data}")
        low = src.lower()
        if not low.startswith("<!doctype html"):
            issues.append("sin <!DOCTYPE html>")
        if "<html" not in low or 'lang="' not in low:
            issues.append("sin <html lang=...>")
        if "<title" not in low:
            issues.append("sin <title>")
        if 'name="viewport"' not in low:
            issues.append("sin meta viewport")
        ids = re_ids(src)
        for d, n in Counter(ids).items():
            if n > 1:
                issues.append(f"id duplicado '{d}' ({n}x)")
        for m in re.finditer(r"<img\b([^>]*)>", src, re.I | re.S):
            if "alt=" not in m.group(1).lower():
                issues.append("<img> sin alt")
        idset = set(ids)
        for m in re.finditer(r"<label\b([^>]*)>", src, re.I | re.S):
            fm = re.search(r'for=["\']([^"\']+)["\']', m.group(1), re.I)
            if fm and fm.group(1) not in idset:
                issues.append(f"<label for='{fm.group(1)}'> sin id objetivo")
        for m in re.finditer(r"<button\b([^>]*)>", src, re.I):
            if "type=" not in m.group(1).lower():
                issues.append("<button> sin type")
        if issues:
            fails.append(f"{rel(p)}: " + " | ".join(issues[:4]) + (" ..." if len(issues) > 4 else ""))
        else:
            ok += 1
    return ok, fails, len(files)


def re_ids(src):
    return re.findall(r'\bid=["\']([^"\']+)["\']', src, re.I)


# ---------- JS ----------
def _node_check(code):
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "check.mjs")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(code)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        return r.returncode == 0, (r.stderr or r.stdout).strip()


def check_js_inline():
    ok, fails = 0, []
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        files.extend(os.path.join(dirpath, f) for f in filenames if f.endswith(".html"))
    for p in sorted(files):
        src = open(p, encoding="utf-8", errors="replace").read()
        for i, m in enumerate(re.finditer(r"<script\b([^>]*)>(.*?)</script>", src, re.S | re.I)):
            attrs, body = m.group(1), m.group(2)
            if "src=" in attrs.lower() or not body.strip():
                continue
            mt = re.search(r'type=["\']([^"\']+)["\']', attrs, re.I)
            if mt and mt.group(1).lower() not in ("text/javascript", "application/javascript", "module", ""):
                continue
            good, err = _node_check(body)
            if good:
                ok += 1
            else:
                line = src[:m.start()].count("\n") + 1
                fails.append(f"{rel(p)} L{line} script#{i}: {err.splitlines()[0] if err else 'error'}")
    return ok, fails


def check_js_files():
    ok, fails = 0, []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith(".js"):
                continue
            p = os.path.join(dirpath, fn)
            good, err = _node_check(open(p, encoding="utf-8", errors="replace").read())
            if good:
                ok += 1
            else:
                first = err.splitlines()[0] if err else "error"
                fails.append(f"{rel(p)}: {first}")
    return ok, fails


# ---------- despliegue ----------
def check_deploy_drift():
    problems = []
    for f in KEY_ASSETS:
        repo = os.path.join(ROOT, f)
        dep = os.path.join(ROOT, "worker/public", f)
        if not os.path.exists(repo):
            problems.append(f"{f}: falta en repo")
        elif not os.path.exists(dep):
            problems.append(f"{f}: no está en worker/public (no desplegado)")
        elif open(repo, "rb").read() != open(dep, "rb").read():
            problems.append(f"{f}: repo != worker/public")
    return problems


def check_live_catalog():
    """Compara el catálogo desplegado en producción con el del repo."""
    url = "https://hubie-api.juliiocontreras.workers.dev/assets/catalog.json"
    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
    try:
        r = subprocess.run(
            ["curl", "-sS", "--max-time", "15", "-A", ua, url],
            capture_output=True, text=True, timeout=30,
        )
        if r.returncode != 0 or not r.stdout.strip():
            return None, [f"producción no respondió: {(r.stderr or 'sin cuerpo')[:120]}"]
        live = json.loads(r.stdout)
    except Exception as e:
        return None, [f"no se pudo verificar producción: {e}"]
    repo = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
    problems = []
    for k in ("suites", "tools", "extras", "rules"):
        a = {str(i.get("id") or i.get("sku") or i.get("code")) for i in live.get(k, []) if isinstance(i, dict)}
        b = {str(i.get("id") or i.get("sku") or i.get("code")) for i in repo.get(k, []) if isinstance(i, dict)}
        if a != b:
            problems.append(f"{k}: producción={len(a)} repo={len(b)}")
    return (not problems), problems


def main():
    print("=" * 62)
    print("VALIDADOR DE SALUD · Hubie")
    print("=" * 62)
    total_issues = 0

    ok, fails, n = check_json()
    print(f"\n[1] JSON válido ......... {ok}/{n} archivos")
    for f in fails:
        print("    ✗", f)
    total_issues += len(fails)

    ok, problems = check_catalog_sync()
    print(f"[2] Catálogo vs respaldo . {'OK' if ok else 'DESALINEADO'} (último respaldo)")
    for p in problems:
        print("    ✗", p)
    total_issues += len(problems)

    ok, fails, n = check_html()
    print(f"[3] HTML estructurado ... {ok}/{n} páginas")
    for f in fails[:10]:
        print("    ✗", f)
    if len(fails) > 10:
        print(f"    ... y {len(fails)-10} más")
    total_issues += len(fails)

    ok, fails = check_js_inline()
    print(f"[4] JS inline ........... {ok} bloques válidos")
    for f in fails[:10]:
        print("    ✗", f)
    total_issues += len(fails)

    ok, fails = check_js_files()
    print(f"[5] JS archivos ......... {ok} archivos válidos")
    for f in fails[:10]:
        print("    ✗", f)
    total_issues += len(fails)

    drift = check_deploy_drift()
    print(f"[6] Repo vs worker/public {'OK' if not drift else 'DRIFT'}")
    for p in drift:
        print("    ✗", p)
    total_issues += len(drift)

    live_ok, live_problems = check_live_catalog()
    if live_ok is None:
        print(f"[7] Producción (catálogo) ... NO VERIFICABLE ({live_problems[0]})")
    else:
        print(f"[7] Producción (catálogo) ... {'OK' if live_ok else 'DESALINEADO'}")
        for p in live_problems:
            print("    ✗", p)
        total_issues += len(live_problems)

    print("\n" + "-" * 62)
    print("RESULTADO:", "todo OK" if total_issues == 0 else f"{total_issues} hallazgo(s)")
    return 1 if total_issues else 0


if __name__ == "__main__":
    sys.exit(main())