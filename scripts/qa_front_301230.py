import os, re, json, subprocess, tempfile, shutil, sys
from html.parser import HTMLParser

ROOT = r"C:/Users/julii/hubie"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.errors = []
        self.ids = {}
        self.dups = {}
        self.scripts = []
        self.assets = []
        self._script_buf = None
        self._script_type = None
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.setdefault(d["id"], 0)
            self.ids[d["id"]] += 1
        if tag in ("script", "style"):
            self._script_buf = []
            self._script_type = d.get("type", "") or ("text/css" if tag == "style" else "")
            if tag == "script" and "src" in d:
                self.assets.append(d["src"])
            return
        if tag == "script":
            self._script_buf = []
            self._script_type = d.get("type", "")
            return
        if tag == "style":
            self._script_buf = []
            self._script_type = "text/css"
            return
        if tag in VOID:
            return
        self.stack.append((tag, self.getpos()))
        for k, v in attrs:
            if k in ("src", "href") and v and not v.startswith(("http://", "https://", "#", "mailto:", "tel:", "data:")):
                self.assets.append(v)
    def handle_startendtag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids[d["id"]] = self.ids.get(d["id"], 0) + 1
        if tag in ("script", "style"):
            if "src" in d:
                self.assets.append(d["src"])
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            if self._script_buf is not None:
                self.scripts.append((self._script_type, "".join(self._script_buf)))
                self._script_buf = None
            return
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"</{tag}> sin apertura en {self.getpos()}")
            return
        if self.stack[-1][0] == tag:
            self.stack.pop()
            return
        # buscar en la pila
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.errors.append(f"</{tag}> cierra fuera de orden; abierto {self.stack[i]} en {self.stack[i][1]}, pila actual {self.stack[i+1:]}")
                del self.stack[i:]
                return
        self.errors.append(f"</{tag}> sin apertura en {self.getpos()}")
    def handle_data(self, data):
        if self._script_buf is not None:
            self._script_buf.append(data)

def check_html(path):
    src = open(path, encoding="utf-8-sig").read()
    c = Checker()
    c.feed(src)
    c.close()
    dups = {k: v for k, v in c.ids.items() if v > 1}
    return {"file": os.path.relpath(path, ROOT), "ids": c.ids, "unclosed": c.stack, "errors": c.errors, "dups": dups,
            "scripts": c.scripts, "assets": c.assets}

def check_js_syntax(code, name, module):
    d = tempfile.mkdtemp(dir=r"C:/Users/julii/AppData/Local/hermes/cache/scratch")
    ext = ".mjs" if module else ".js"
    p = os.path.join(d, name.replace(os.sep, "_").replace("/", "_") + ext)
    open(p, "w", encoding="utf-8").write(code)
    r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
    shutil.rmtree(d, ignore_errors=True)
    return r.returncode == 0, (r.stderr or r.stdout).strip()[:1200]

def main():
    targets = [
        os.path.join(ROOT, "madre", "app.html"),
        os.path.join(ROOT, "app", "index.html"),
        os.path.join(ROOT, "worker", "public", "app", "index.html"),
        os.path.join(ROOT, "index.html"),
    ]
    total = 0
    print("== HTML ==")
    for t in targets:
        if not os.path.exists(t):
            print("NO EXISTE", os.path.relpath(t, ROOT)); total += 1; continue
        r = check_html(t)
        print(f"\n{r['file']}: ids={len(r['ids'])} dups={len(r['dups'])} scripts_inline={len(r['scripts'])} assets_refs={len(r['assets'])}")
        if r["errors"]:
            total += len(r["errors"]); print("  ERRORES de anidamiento:", len(r["errors"]))
            for e in r["errors"][:20]: print("   -", e)
        if r["unclosed"]:
            total += len(r["unclosed"]); print("  tags sin cerrar:", len(r["unclosed"]))
            for tag, pos in r["unclosed"][:20]: print(f"   - <{tag}> abierto en {pos}")
        if r["dups"]:
            total += len(r["dups"]); print("  ids duplicados:", list(r["dups"])[:10])
        # sintaxis de scripts inline
        for i, (typ, code) in enumerate(r["scripts"]):
            if typ == "text/css" or "json" in typ.lower(): continue
            if not code.strip(): continue
            ok, err = check_js_syntax(code, f"inline_{i}", "module" in typ)
            if not ok:
                total += 1; print("  ERROR JS inline", i, ":", err)
    # assets locales referenciados
    print("\n== assets locales referenciados ==")
    for t in targets:
        if not os.path.exists(t): continue
        r = check_html(t)
        missing = []
        for a in r["assets"]:
            if a.startswith(("http", "#", "mailto:", "tel:", "data:", "/api/")) or "?" in a: continue
            p = a.lstrip("/")
            if not os.path.exists(os.path.join(ROOT, p)):
                missing.append(a)
        if missing:
            print(f"{os.path.relpath(t, ROOT)}: faltan {len(missing)}")
            for m in missing[:15]: print("   -", m)
            total += len(missing)
    # sintaxis JS de la app
    print("\n== sintaxis JS de assets ==")
    js_files = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "assets")):
        dirnames[:] = [d for d in dirnames if d not in ("node_modules",)]
        for f in filenames:
            if f.endswith(".js"): js_files.append(os.path.join(dirpath, f))
    for p in sorted(js_files):
        code = open(p, encoding="utf-8-sig").read()
        ok, err = check_js_syntax(code, os.path.basename(p), True)
        if not ok:
            total += 1; print("FALTA sintaxis:", os.path.relpath(p, ROOT), "|", err.splitlines()[0] if err else "?")
    print("JS revisados:", len(js_files))
    # JSON
    print("\n== JSON data/backup/2026-12-30 ==")
    day = os.path.join(ROOT, "data", "backup", "2026-12-30")
    js = 0
    for root, dirs, files in os.walk(day):
        for f in files:
            if not f.endswith(".json"): continue
            js += 1
            try: json.load(open(os.path.join(root, f), encoding="utf-8-sig"))
            except Exception as e:
                total += 1; print("JSON INVALIDO:", os.path.relpath(os.path.join(root, f), ROOT), e)
    print("JSON validos:", js, "invalidos:", 0 if total == 0 else "ver arriba")
    print("\n== TOTAL problemas:", total)

if __name__ == "__main__":
    main()