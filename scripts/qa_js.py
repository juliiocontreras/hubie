#!/usr/bin/env python3
"""QA: extrae scripts inline de los HTML y valida sintaxis con node --check.

Salta los bloques no-JS (JSON-LD y similares) y los scripts con src.
"""
import json, os, re, subprocess, tempfile

ROOT = "C:/Users/julii/hubie"
FILES = ["madre/app.html", "app/index.html", "index.html",
         "worker/public/madre/app.html", "worker/public/app/index.html", "worker/public/index.html"]
JS_TYPES = {"", "text/javascript", "application/javascript", "module"}

out = []
for f in FILES:
    p = os.path.join(ROOT, f)
    s = open(p, encoding="utf-8", errors="replace").read()
    blocks = re.findall(r"<script([^>]*)>([\s\S]*?)</script>", s, re.I)
    errs = []
    n = 0
    for i, (attrs, body) in enumerate(blocks, 1):
        if re.search(r'src=["\'][^"\']+', attrs):
            continue
        type_match = re.search(r'type=["\']([^"\']+)', attrs, re.I)
        if type_match and type_match.group(1).lower() not in JS_TYPES:
            continue
        if not body.strip():
            continue
        n += 1
        tmp = os.path.join(os.environ.get("TMPDIR", tempfile.gettempdir()), "qa_%d_%d.js" % (i, abs(hash(f)) % 100000))
        open(tmp, "w", encoding="utf-8").write(body)
        try:
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if r.returncode != 0:
                errs.append("bloque %d: %s" % (i, (r.stderr or r.stdout).strip().splitlines()[0][:300]))
        finally:
            os.unlink(tmp)
    out.append({"archivo": f, "scripts": n, "errores": errs})
print(json.dumps(out, ensure_ascii=False, indent=2))
