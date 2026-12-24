#!/usr/bin/env python3
"""QA Hubie: sintaxis JS inline + balance HTML + referencias locales."""
import re, os, subprocess, tempfile, json

ROOT = "C:/Users/julii/hubie"
PUB = os.path.join(ROOT, "worker", "public")
FILES = ["madre/app.html", "app/index.html", "index.html",
         "worker/public/madre/app.html", "worker/public/app/index.html", "worker/public/index.html"]

def resolve(ref, page):
    ref = ref.split("?")[0].split("#")[0]
    if ref.startswith(("http", "//", "mailto:", "tel:", "data:", "/api/")):
            return True
    if ref.startswith("/"):
        return (os.path.exists(os.path.join(PUB, ref.lstrip("/")))
                or os.path.exists(os.path.join(ROOT, ref.lstrip("/"))))
    return os.path.exists(os.path.join(os.path.dirname(page), ref))

def main():
    out = []
    for f in FILES:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            out.append({"archivo": f, "problemas": ["NO EXISTE"], "paneles": []})
            continue
        s = open(p, encoding="utf-8", errors="replace").read()
        problemas = []
        if not s.lower().lstrip().startswith("<!doctype html>"):
            problemas.append("falta <!DOCTYPE html>")
        if not re.search(r"</html>\s*$", s, re.I):
            problemas.append("falta </html> al final")
        for tag in ("html", "head", "body", "header", "nav", "main", "section", "div", "script", "style", "table", "form", "ul", "ol"):
            o = len(re.findall(r"<%s(?=[\s>])" % tag, s, re.I))
            c = len(re.findall(r"</%s>" % tag, s, re.I))
            if o != c:
                problemas.append("%s abierto=%d cerrado=%d" % (tag, o, c))
        ids = re.findall(r'\bid=["\']([^"\']+)["\']', s)
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            problemas.append("id duplicados: %s" % dupes[:10])
        refs = set(re.findall(r'(?:href|src)=["\']([^"\']+)', s, re.I))
        bad = sorted(r for r in refs if not resolve(r, p))
        if bad:
            problemas.append("referencias locales inexistentes: %s" % bad[:10])
        paneles = sorted(set(re.findall(r'id="(?:view|panel|page|screen)-([a-z0-9-]+)"', s, re.I)))
        if not paneles:
            paneles = sorted(set(re.findall(r'data-(?:view|page|screen)=["\']([a-z0-9-]+)', s, re.I)))
        scripts = re.findall(r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)[^>]*>([\s\S]*?)</script>", s, re.I)
        js_errs = []
        for i, b in enumerate(scripts, 1):
            if not b.strip():
                continue
            tmp = os.path.join(tempfile.gettempdir(), "qa_js_%d_%d.js" % (abs(hash(f)) % 100000, i))
            open(tmp, "w", encoding="utf-8").write(b)
            try:
                r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
                if r.returncode != 0:
                    lines = (r.stderr or r.stdout).strip().splitlines()
                    js_errs.append("bloque %d: %s" % (i, " | ".join(lines[:3])[:400]))
            finally:
                os.unlink(tmp)
        out.append({"archivo": f, "bytes": len(s), "paneles": paneles,
                    "n_paneles": len(paneles), "scripts_inline": len(scripts),
                    "js_errores": js_errs, "problemas": problemas})
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()