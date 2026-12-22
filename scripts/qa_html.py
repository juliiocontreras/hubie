#!/usr/bin/env python3
"""QA Hubie: balance de etiquetas HTML y sintaxis JS (extract de <script>)."""
import re, json, os, subprocess, sys, tempfile

ROOT = "C:/Users/julii/hubie"
FILES = [
    "madre/app.html",
    "app/index.html",
    "index.html",
    "worker/public/madre/app.html",
    "worker/public/app/index.html",
    "worker/public/index.html",
]
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

def check_html(path):
    s = open(path, encoding="utf-8", errors="replace").read()
    res = {"archivo": path, "bytes": len(s), "problemas": []}
    if not s.lower().lstrip().startswith("<!doctype html>"):
        res["problemas"].append("falta <!DOCTYPE html>")
    if not re.search(r"</html>\s*$", s, re.I):
        res["problemas"].append("falta </html> al final")
    for tag in ("html", "head", "body", "header", "nav", "main", "section", "div", "script", "style", "table", "form"):
        opens = len(re.findall(r"<%s(?=[\s>])" % tag, s, re.I))
        closes = len(re.findall(r"</%s>" % tag, s, re.I))
        if opens != closes:
            res["problemas"].append("%s abierto=%d cerrado=%d" % (tag, opens, closes))
    # script/style balance
    for tag in ("script", "style"):
        o = len(re.findall(r"<%s(?=[\s>])" % tag, s, re.I))
        c = len(re.findall(r"</%s>" % tag, s, re.I))
        if o != c:
            res["problemas"].append("%s abierto=%d cerrado=%d" % (tag, o, c))
    # id duplicados
    ids = re.findall(r'\bid=["\']([^"\']+)["\']', s)
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        res["problemas"].append("id duplicados: %s" % sorted(dupes)[:8])
    # href/src rotos locales (sin protocolo, sin #)
    refs = set(re.findall(r'(?:href|src)=["\'](?!#|data:|https?:|mailto:|tel:)([^"#]+)', s, re.I))
    missing = [r for r in refs if not os.path.exists(os.path.join(os.path.dirname(path), r.split("?")[0].split("#")[0]))]
    if missing:
        res["problemas"].append("rutas locales inexistentes: %s" % sorted(set(missing))[:8])
    # paneles
    panels = sorted(set(re.findall(r'id="panel-([a-z0-9-]+)"', s, re.I))) or sorted(set(re.findall(r'data-panel=["\']([a-z0-9-]+)["\']', s, re.I)))
    res["paneles"] = panels
    res["n_paneles"] = len(panels)

    # JS: extraer scripts con src y sin src
    scripts = re.findall(r"<script([^>]*)>(.*?)</script>", s, re.S | re.I)
    inline = 0
    for attrs, body in scripts:
        src = re.search(r'src=["\']([^"\']+)', attrs)
        if src:
            continue
        body = body.strip()
        if not body:
            continue
        inline += 1
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(body)
            tmp = tf.name
        try:
            p = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if p.returncode != 0:
                err = p.stderr.strip().splitlines()
                res["problemas"].append("JS syntax inline: %s" % (err[0][:200] if err else "error"))
        finally:
            os.unlink(tmp)
    res["scripts_inline"] = inline
    return res

if __name__ == "__main__":
    out = []
    for f in FILES:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p):
            out.append({"archivo": f, "problemas": ["NO EXISTE"], "n_paneles": 0})
            continue
        out.append(check_html(p))
    print(json.dumps(out, ensure_ascii=False, indent=2))