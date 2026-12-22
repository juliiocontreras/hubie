#!/usr/bin/env python3
"""QA: extrae scripts inline de los HTML y valida sintaxis con node --check."""
import re, os, subprocess, tempfile, json

ROOT = "C:/Users/julii/hubie"
FILES = ["madre/app.html", "app/index.html", "index.html",
         "worker/public/madre/app.html", "worker/public/app/index.html", "worker/public/index.html"]

out = []
for f in FILES:
    p = os.path.join(ROOT, f)
    s = open(p, encoding="utf-8", errors="replace").read()
    blocks = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>", s, re.I)
    errs = []
    for i, b in enumerate(blocks, 1):
        if not b.strip():
            continue
        tmp = os.path.join(os.environ.get("TMPDIR", tempfile.gettempdir()), "qa_%d_%d.js" % (i, abs(hash(f)) % 100000))
        open(tmp, "w", encoding="utf-8").write(b)
        try:
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if r.returncode != 0:
                errs.append("bloque %d: %s" % (i, (r.stderr or r.stdout).strip().splitlines()[0][:300]))
        finally:
            os.unlink(tmp)
    out.append({"archivo": f, "scripts": len(blocks), "errores": errs})
print(json.dumps(out, ensure_ascii=False, indent=2))