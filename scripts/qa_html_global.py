#!/usr/bin/env python3
"""QA 24/7: barrido global de HTML (etiquetas, IDs, rutas) y JS inline en todo el repo."""
import os, re, subprocess, tempfile, glob

ROOT = "C:/Users/julii/hubie"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

def check(path):
    rel = os.path.relpath(path, ROOT)
    s = open(path, encoding="utf-8", errors="replace").read()
    probs = []
    if not s.lower().lstrip().startswith("<!doctype html>"):
        probs.append("sin doctype")
    if not re.search(r"</html>\s*$", s, re.I):
        probs.append("sin </html> final")
    for tag in ("html","head","body","header","nav","main","section","div","form","table","ul","ol","article","aside","footer"):
        o = len(re.findall(r"<%s[\s>]" % tag, s, re.I))
        c = len(re.findall(r"</%s>" % tag, s, re.I))
        if o != c:
            probs.append(f"<{tag}> {o}/{c}")
    ids = re.findall(r'\bid=["\']([^"\']+)["\']', s)
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        probs.append(f"ID duplicados: {sorted(dupes)[:5]}")
    # JS inline (sin JSON-LD ni externos)
    for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", s, re.S | re.I):
        if re.search(r"src=[\"']", attrs, re.I): continue
        if "application/ld+json" in attrs: continue
        body = body.strip()
        if not body: continue
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(body); tmp = tf.name
        try:
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if r.returncode != 0:
                err = (r.stderr or "").strip().splitlines()
                probs.append(f"JS inline: {(err[0] if err else 'error')[:160]}")
        finally:
            os.unlink(tmp)
    return rel, probs

def main():
    files = [p for p in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
             if "node_modules" not in p and "/.git/" not in p]
    malos = []
    for p in sorted(files):
        rel, probs = check(p)
        if probs:
            malos.append((rel, probs))
    print(f"HTML revisados: {len(files)}")
    print(f"Con problemas: {len(malos)}")
    for rel, probs in malos:
        print(f"  ❌ {rel}")
        for x in probs[:6]: print("      -", x)

if __name__ == "__main__":
    main()