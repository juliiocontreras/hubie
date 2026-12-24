#!/usr/bin/env python3
"""QA 24/7 Hubie: HTML, JS (inline + externos), datos y rutas.

Corrige los falsos positivos de qa_html.py: rutas absolutas (/api/...), JSON-LD
(no es JS) y nodos vacíos. Incluye node --check de todos los .js del repo.
"""
import json, os, re, subprocess, tempfile, sys

ROOT = "C:/Users/julii/hubie"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
PAGES = ["madre/app.html", "app/index.html", "index.html", "worker/public/madre/app.html",
         "worker/public/app/index.html", "worker/public/index.html"]

def check_html(rel):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8", errors="replace").read()
    probs = []
    if not s.lower().lstrip().startswith("<!doctype html>"):
        probs.append("falta <!DOCTYPE html>")
    if not re.search(r"</html>\s*$", s, re.I):
        probs.append("falta </html> al final")
    for tag in ("html","head","body","header","nav","main","section","div","table","form","ul","ol","article"):
        o = len(re.findall(r"<%s[\s>]" % tag, s, re.I))
        c = len(re.findall(r"</%s>" % tag, s, re.I))
        if o != c:
            probs.append(f"<{tag}> abierto={o} cerrado={c}")
    for tag in ("script","style"):
        o = len(re.findall(r"<%s[\s>]" % tag, s, re.I))
        c = len(re.findall(r"</%s>" % tag, s, re.I))
        if o != c:
            probs.append(f"<{tag}> abierto={o} cerrado={c}")
    ids = re.findall(r'\bid=["\']([^"\']+)["\']', s)
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        probs.append(f"id duplicados: {sorted(dupes)[:10]}")
    # rutas locales: solo relativas o absolutas dentro del sitio (no /api/, /app/ SPA)
    refs = set(re.findall(r'(?:href|src)=["\'](?!#|data:|https?:|mailto:|tel:)([^"#]+)', s, re.I))
    missing = []
    for r in refs:
        pth = r.split("?")[0].split("#")[0]
        if pth.startswith("/api/"):
            continue
        if pth in ("/app/", "/app/?demo=1"):
            continue
        if pth.startswith("/"):
            # ruta servida por el worker; solo falla si el archivo no existe y no es endpoint
            cand = os.path.join(ROOT, "worker", "public", pth.lstrip("/"))
            if os.path.exists(cand):
                continue
            if os.path.exists(os.path.join(ROOT, pth.lstrip("/"))):
                continue
            missing.append(pth)
        else:
            if not os.path.exists(os.path.join(os.path.dirname(path), pth)):
                missing.append(pth)
    if missing:
        probs.append(f"rutas locales inexistentes: {sorted(set(missing))[:8]}")
    # vistas/paneles
    views = sorted(set(re.findall(r'data-view=["\']([a-z0-9-]+)["\']', s, re.I)))
    panels = sorted(set(re.findall(r'id="view-([a-z0-9-]+)"', s, re.I)))
    scripts_inline = 0
    for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", s, re.S | re.I):
        if re.search(r"src=[\"']", attrs, re.I):
            continue
        if 'application/ld+json' in attrs:
            continue  # JSON-LD es datos, no JS
        body = body.strip()
        if not body:
            continue
        scripts_inline += 1
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(body); tmp = tf.name
        try:
            p = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if p.returncode != 0:
                err = (p.stderr or "").strip().splitlines()
                probs.append(f"JS inline: {err[0][:180] if err else 'error'}")
        finally:
            os.unlink(tmp)
    return {"archivo": rel, "bytes": len(s), "problemas": probs, "vistas": views,
            "secciones": panels, "js_inline": scripts_inline}

def js_files():
    out = []
    for base in ("assets", "worker/src", "worker/public"):
        p = os.path.join(ROOT, base)
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                if "node_modules" in root: continue
                for f in files:
                    if f.endswith(".js"):
                        out.append(os.path.join(root, f))
    return sorted(out)

def check_js(path):
    rel = os.path.relpath(path, ROOT)
    ext = ".mjs" if os.path.basename(path) in ("app-console.js","admin-console.js") or b"import" in open(path,"rb").read(4000) else ".js"
    with tempfile.NamedTemporaryFile("w", suffix=ext, delete=False, encoding="utf-8") as tf:
        tf.write(open(path, encoding="utf-8", errors="replace").read()); tmp = tf.name
    try:
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
    finally:
        os.unlink(tmp)
    return rel, r.returncode == 0, (r.stderr or "").strip().splitlines()[:2]

def main():
    print("== HTML ==")
    html_ok = True
    for p in PAGES:
        if not os.path.exists(os.path.join(ROOT, p)):
            print(f"  ❌ {p}: NO EXISTE"); html_ok = False; continue
        r = check_html(p)
        st = "✅" if not r["problemas"] else "❌"
        print(f"  {st} {p} ({r['bytes']} B) js_inline={r['js_inline']} vistas={r['vistas']}")
        for x in r["problemas"]:
            print(f"      - {x}")
        html_ok = html_ok and not r["problemas"]
    print("\n== JS externos ==")
    js_ok = True
    for f in js_files():
        rel, ok, err = check_js(f)
        if not ok:
            js_ok = False
            print(f"  ❌ {rel}")
            for e in err: print("      ", e[:200])
    print(f"  {'✅' if js_ok else '❌'} {len(js_files())} archivos JS verificados")
    print("\n== DATOS ==")
    import glob
    bad_json = []
    for p in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
        if "node_modules" in p or "/.git/" in p: continue
        try: json.load(open(p, encoding="utf-8"))
        except Exception as e: bad_json.append((os.path.relpath(p, ROOT), str(e)[:100]))
    print(f"  JSON del repo: {len(glob.glob(os.path.join(ROOT,'**','*.json'), recursive=True)) - len(bad_json)} válidos, {len(bad_json)} inválidos")
    for b in bad_json[:10]: print("   ❌", b)
    leg = os.path.join(ROOT, "data", "backup", "legados")
    suites = json.load(open(os.path.join(leg, "suites.json"), encoding="utf-8"))
    tools = json.load(open(os.path.join(leg, "tools.json"), encoding="utf-8"))
    tools_x = json.load(open(os.path.join(leg, "tools_extras.json"), encoding="utf-8"))
    def ids(d):
        return {r.get("id") for r in (d if isinstance(d, list) else d.get("items", [])) if isinstance(r, dict) and r.get("id")}
    allt = ids(tools) | ids(tools_x)
    missing = []
    for s in suites:
        for t in (s.get("tools") or []):
            tid = t.get("id") if isinstance(t, dict) else t
            if tid and tid not in allt:
                missing.append((s.get("id"), tid))
    print(f"  suites.json: {len(suites)} · tools.json: {len(tools)} · tools_extras.json: {len(tools_x)}")
    print(f"  referencias de tools sin solución: {len(missing)} {missing[:5]}")
    cat = json.load(open(os.path.join(ROOT, "assets", "catalog.json"), encoding="utf-8"))
    ct = ids(cat.get("tools", []))
    cat_missing = [(s.get("id"), t.get("id")) for s in cat.get("suites", [])
                   for t in (s.get("tools") or [])
                   if isinstance(t, dict) and t.get("id") and t.get("id") not in ct]
    print(f"  catalog.json: {len(cat.get('suites', []))} suites · {len(ct)} tools · refs sin solución: {len(cat_missing)} {cat_missing[:5]}")
    print("\n== RUTAS ==")
    live = json.load(open(os.path.join(ROOT, "data", "backup", "verificacion_qa.json"), encoding="utf-8"))
    print(f"  última verificación: {live.get('fecha')} · ok={live.get('ok')} · fallos={live.get('problemas')}")

if __name__ == "__main__":
    main()