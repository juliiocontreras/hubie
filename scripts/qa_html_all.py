#!/usr/bin/env python3
"""QA HTML global: todos los .html del repo (excluye presentaciones y node_modules)."""
import os, re, json, subprocess, tempfile

ROOT = "C:/Users/julii/hubie"
PUB = os.path.join(ROOT, "worker", "public")
SKIP_DIRS = {".git", "node_modules", "presentaciones", "__pycache__", ".pytest_cache"}
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
NON_JS_TYPE = {"application/ld+json", "application/json", "text/template", "text/x-handlebars-template"}

def resolve(ref, page):
    ref = ref.split("?")[0].split("#")[0]
    if ref.startswith(("http", "//", "mailto:", "tel:", "data:")):
        return True
    if ref.startswith("/"):
        # rutas de API no son archivos: /api/auth/google/start etc.
        if ref.startswith("/api/"):
            return True
        return (os.path.exists(os.path.join(PUB, ref.lstrip("/")))
                or os.path.exists(os.path.join(ROOT, ref.lstrip("/"))))
    return os.path.exists(os.path.join(os.path.dirname(page), ref))

def main():
    files = []
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in fs:
            if fn.endswith(".html"):
                files.append(os.path.join(base, fn))
    files.sort()
    out = []
    for p in files:
        s = open(p, encoding="utf-8", errors="replace").read()
        problemas = []
        if not s.lower().lstrip().startswith("<!doctype html>"):
            problemas.append("falta DOCTYPE")
        if not re.search(r"</html>\s*$", s, re.I):
            problemas.append("falta </html>")
        for tag in ("html", "head", "body", "header", "nav", "main", "section", "div", "script", "style", "table", "form", "ul", "ol", "button", "a"):
            o = len(re.findall(r"<%s(?=[\s>])" % tag, s, re.I))
            c = len(re.findall(r"</%s>" % tag, s, re.I))
            if o != c:
                problemas.append("%s abierto=%d cerrado=%d" % (tag, o, c))
        ids = re.findall(r'\bid=["\']([^"\']+)["\']', s)
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problemas.append("id duplicados: %s" % dupes[:6])
        refs = set(re.findall(r'(?:href|src)=["\']([^"\']+)', s, re.I))
        bad = sorted(r for r in refs if not resolve(r, p))
        if bad:
            problemas.append("rutas inexistentes: %s" % bad[:6])
        # JS inline (saltando JSON-LD y otros tipos no-JS)
        js_errs = []
        for i, m in enumerate(re.finditer(r"<script([^>]*)>([\s\S]*?)</script>", s, re.I), 1):
            attrs, body = m.group(1), m.group(2)
            if re.search(r'type=["\']([^"\']+)', attrs, re.I):
                t = re.search(r'type=["\']([^"\']+)', attrs, re.I).group(1).lower()
                if t in NON_JS_TYPE:
                    continue
            if not body.strip():
                continue
            tmp = os.path.join(tempfile.gettempdir(), "qa_h_%d_%d.js" % (abs(hash(p)) % 100000, i))
            open(tmp, "w", encoding="utf-8").write(body)
            try:
                r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
                if r.returncode != 0:
                    lines = (r.stderr or r.stdout).strip().splitlines()
                    js_errs.append("bloque %d: %s" % (i, " | ".join(lines[:2])[:300]))
            finally:
                os.unlink(tmp)
        if js_errs:
            problemas.extend(js_errs)
        out.append({"archivo": os.path.relpath(p, ROOT), "bytes": len(s),
                    "n_scripts": len(re.findall(r"<script", s, re.I)),
                    "problemas": problemas})
    print(json.dumps({"archivos": len(out), "con_problemas": [o for o in out if o["problemas"]]}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()