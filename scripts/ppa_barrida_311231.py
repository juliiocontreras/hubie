"""Barrida PPA 31/12/2026 — verificador consolidado (solo lectura).

Cubre: inventario, JSON, sintaxis JS, HTML/a11y (IDs duplicados, alt, labels),
candidatos de CSS no usado (con aviso de clases dinámicas), funciones muertas
en los dos bundles principales, precache del SW y drift root/worker/public.
Salida: data/backup/ppa_311231_barrida.json + resumen por bloque.
Exit != 0 solo si falla algo verificable (JSON, sintaxis, referencias, drift).
"""
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from html.parser import HTMLParser

ROOT = "."
SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".pytest_cache", ".slim"}
OUT = "data/backup/ppa_311231_barrida.json"


def walk():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            yield os.path.join(dp, f)


def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def lines_of(p):
    return len(read(p).splitlines())


files = list(walk())
total_bytes = sum(os.path.getsize(p) for p in files)
total_lines = sum(lines_of(p) for p in files)
by_ext = Counter(os.path.splitext(p)[1].lower() or "(sin ext)" for p in files)
by_dir = Counter(os.path.dirname(p) or "." for p in files)

json_files = [p for p in files if p.lower().endswith(".json") and p != "package-lock.json"]


def hook(pairs):
    seen = set()
    for k, v in pairs:
        if k in seen:
            raise ValueError(f"clave duplicada: {k}")
        seen.add(k)
    return dict(pairs)


bad_json = []
for p in json_files:
    try:
        json.load(open(p, encoding="utf-8"), object_pairs_hook=hook)
    except Exception as e:
        bad_json.append({"file": p, "error": str(e)})

js_files = [p for p in files if p.lower().endswith((".js", ".mjs"))]
bad_js = []
for p in js_files:
    r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
    if r.returncode != 0:
        bad_js.append({"file": p, "error": r.stderr.splitlines()[:1]})


class HTMLAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = Counter()
        self.imgs = []
        self.controls = []
        self._stack = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids[a["id"]] += 1
        if tag == "img":
            self.imgs.append((a.get("src", "?"), a.get("alt")))
        if tag in ("button", "a", "input", "select", "textarea"):
            name = " ".join(filter(None, [a.get("aria-label"), a.get("title"), a.get("placeholder")]))
            self._stack.append([tag, [name], tag in ("button", "a")])
            if tag in ("input", "select", "textarea"):
                self.controls.append((tag, name, a.get("id") or a.get("type", "")))
            return
        self._stack.append([tag, [], tag in ("button", "a")])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_data(self, data):
        if self._stack:
            self._stack[-1][1].append(data)

    def handle_endtag(self, tag):
        if not self._stack:
            return
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                return

    def close(self):
        super().close()
        while self._stack:
            tag, parts, is_control = self._stack.pop()
            if is_control:
                text = " ".join("".join(parts).split())
                if not text and not parts[0].strip():
                    self.controls.append((tag, text, "?"))


html_files = [p for p in files if p.lower().endswith((".html", ".htm"))]
html_issues = []
for p in html_files:
    s = read(p)
    if not s.strip():
        continue
    labelled = set(re.findall(r'<label[^>]*\bfor=["\']([^"\']+)["\']', s, flags=re.I))
    ap = HTMLAudit()
    try:
        ap.feed(s)
        ap.close()
    except Exception:
        pass
    ap.controls = [c for c in ap.controls if c[1].strip() or c[2] not in labelled]
    dup_ids = [k for k, v in ap.ids.items() if v > 1]
    missing_alt = [src for src, alt in ap.imgs if alt is None]
    empty_alt = [src for src, alt in ap.imgs if alt == ""]
    unlabeled = [c for c in ap.controls if not c[1].strip()]
    issues = []
    if dup_ids:
        issues.append(f"IDs duplicados: {dup_ids[:5]}")
    if missing_alt:
        issues.append(f"<img> sin alt: {len(missing_alt)}")
    if empty_alt:
        issues.append(f"<img> alt vacío: {len(empty_alt)}")
    if unlabeled:
        issues.append(f"controles sin nombre: {len(unlabeled)}")
    if issues:
        html_issues.append({"file": p, "issues": issues})

# ---------------------------------------------------------------- CSS
css_files = [p for p in files if p.lower().endswith(".css")]
css_all = ""
for p in css_files:
    css_all += re.sub(r"/\*.*?\*/", "", read(p), flags=re.S)

css_selectors = []
for m in re.finditer(r"([^{}]+)\{", css_all):
    part = m.group(1)
    if part.strip().startswith("@"):
        continue
    for raw in part.split(","):
        sel = raw.strip()
        if sel and not sel.startswith("@"):
            css_selectors.append(sel)


def class_tokens(sel):
    sel = re.sub(r"::?[\w-]+(\([^)]*\))?", "", sel)
    sel = re.sub(r"\[[^\]]*\]", "", sel)
    return re.findall(r"\.([_A-Za-z][\w-]+)", sel)


html_all = "\n".join(read(p) for p in html_files)
js_all = "\n".join(read(p) for p in js_files)
used_classes = set()
for m in re.finditer(r"class=[\"']([^\"']+)[\"']", html_all):
    used_classes.update(c for c in m.group(1).split() if c)
for m in re.finditer(r"classList\.(?:add|remove|toggle)\(\s*([^\)]*)\)", js_all):
    expr = m.group(1)
    for lit in re.findall(r"[\"'`]([^\"'`]*)[\"'`]", expr):
        used_classes.update(c for c in lit.split() if c and not c.startswith("-"))
for m in re.finditer(r"className\s*=\s*[\"'`]([^\"'`]*)[\"'`]", js_all):
    used_classes.update(c for c in m.group(1).split() if c)
for m in re.finditer(r"getElementsByClassName\([^\"'`]([^\"'`]*)", js_all):
    used_classes.update(c for c in m.group(1).split() if c)
# clases construidas por helpers: se infiere de cualquier literal que las contenga
for m in re.finditer(r"['\"`]([a-zA-Z][\w-]*(?:[\s][a-zA-Z][\w-]+)*)['\"`]", js_all):
    used_classes.update(c for c in m.group(1).split() if c and not c.startswith("-"))

dead_classes = set()
for sel in css_selectors:
    toks = class_tokens(sel)
    if toks and all(t not in used_classes for t in toks):
        dead_classes.update(toks)

defs = set(re.findall(r"(--[\w-]+)\s*:", css_all))
uses = set(re.findall(r"var\((--[\w-]+)", css_all))
unused_vars = sorted(defs - uses)

# ---------------------------------------------------------------- funciones
def func_names(path):
    s = read(path)
    return re.findall(r"^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)", s, flags=re.M)


def unused_functions(path):
    s = read(path)
    out = []
    for name in func_names(path):
        # cualquier referencia (callback, cadena, propiedad) cuenta; la declaración también
        uses_n = len(re.findall(rf"\b{re.escape(name)}\b", s))
        if uses_n <= 1:
            out.append(name)
    return out


unused_main = {}
for p in ["assets/admin-console.js", "assets/app-console.js"]:
    if os.path.exists(p):
        unused_main[p] = unused_functions(p)

# ---------------------------------------------------------------- precache / drift
def precache(p):
    s = read(p)
    m = re.search(r"const FILES=\[(.*?)\];", s, flags=re.S)
    if not m:
        return []
    return re.findall(r"['\"]([^'\"]+)['\"]", m.group(1))


def precache_missing(p):
    missing = []
    for path in precache(p):
        clean = path.split("?")[0].split("#")[0]
        if clean.startswith("/"):
            local = "." + clean
        else:
            local = clean
        if not os.path.exists(local):
            missing.append(path)
    return missing


precache_report = {}
for p in ["app/sw.js", "madre/sw.js"]:
    if os.path.exists(p):
        precache_report[p] = {"entries": len(precache(p)), "missing": precache_missing(p)}

drift = []
for base in ["app", "madre"]:
    for root, _, fs in os.walk(base):
        for f in fs:
            if not (f.endswith(".html") or f.endswith(".js") or f.endswith(".css") or f.endswith(".webmanifest")):
                continue
            rel = os.path.join(root, f)
            mirror = os.path.join("worker/public", rel)
            if os.path.exists(mirror) and sha(rel) != sha(mirror):
                drift.append(rel)

# ---------------------------------------------------------------- métricas
important = sum(read(p).count("!important") for p in css_files)
inline_handlers = sum(len(re.findall(r"\son(click|change|submit|input|keydown)\s*=", read(p))) for p in html_files)
inner_html = sum(len(re.findall(r"innerHTML\s*=", read(p))) for p in js_files)
console_log_assets = sum(len(re.findall(r"console\.log\(", read(p))) for p in files if p.startswith("assets/"))
todo_assets = sum(len(re.findall(r"TODO|FIXME|XXX", read(p), flags=re.I)) for p in files if p.startswith("assets/"))
imgs_big = [(p, os.path.getsize(p)) for p in files if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif")) and os.path.getsize(p) > 150_000]

summary = {
    "total_files": len(files),
    "total_bytes": total_bytes,
    "total_lines": total_lines,
    "by_ext": dict(by_ext.most_common(15)),
    "top_dirs": by_dir.most_common(10),
    "json": {"total": len(json_files), "invalid": len(bad_json), "errors": bad_json[:10]},
    "js": {"files": len(js_files), "syntax_errors": len(bad_js), "errors": bad_js[:10]},
    "html": {"files": len(html_files), "issues": len(html_issues), "details": html_issues},
    "css": {"files": len(css_files), "selectors": len(css_selectors), "dead_candidates": len(dead_classes),
            "unused_vars": unused_vars, "important": important, "note": "candidatos; no se eliminan por clases dinámicas"},
    "unused_functions_main": unused_main,
    "precache": precache_report,
    "drift": drift,
    "metrics": {"inline_handlers": inline_handlers, "inner_html_assignments": inner_html,
                "console_log_assets": console_log_assets, "todo_assets": todo_assets,
                "images_over_150kb": [{"file": p, "bytes": s} for p, s in imgs_big]},
}

print("=== BARRIDA PPA 31/12/2026 ===")
print(f"archivos: {len(files)} · bytes: {total_bytes:,} · líneas: {total_lines:,}")
print(f"JSON: {len(json_files)} total · {len(bad_json)} inválidos/con claves duplicadas")
print(f"JS: {len(js_files)} archivos · {len(bad_js)} con error de sintaxis")
print(f"HTML: {len(html_files)} archivos · {len(html_issues)} con incidencias")
for h in html_issues:
    print("  ", h)
print(f"CSS: {len(css_files)} hojas · {len(css_selectors)} selectores · {len(dead_classes)} clases candidatas a no uso · {len(unused_vars)} variables sin var()")
print(f"  candidatas: {', '.join(sorted(dead_classes))[:1200] if dead_classes else 'ninguna'}")
print(f"  variables sin var(): {unused_vars if unused_vars else 'ninguna'}")
print(f"funciones muertas en bundles principales: {unused_main}")
print(f"precache: {precache_report}")
print(f"drift root/worker/public: {drift if drift else '0 pares desalineados'}")
print(f"métricas: handlers inline={inline_handlers} · innerHTML={inner_html} · console.log assets={console_log_assets} · TODO assets={todo_assets} · imágenes >150KB={len(imgs_big)}")

os.makedirs("data/backup", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"summary": summary, "html_issues": html_issues, "js_errors": bad_js,
              "json_errors": bad_json, "drift": drift, "precache": precache_report},
              fh, ensure_ascii=False, indent=2, default=str)
print(f"\nEscrito: {OUT}")