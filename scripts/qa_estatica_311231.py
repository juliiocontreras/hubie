#!/usr/bin/env python3
"""Verificación estática de Hubie: JSON + HTML bien formado + referencias locales.
Solo lectura: no modifica archivos del repo."""
import os, re, json, sys
from html.parser import HTMLParser

ROOT = r"C:/Users/julii/hubie"
SKIP = {"node_modules", ".git", "__pycache__", ".pytest_cache", "data/backup/legados"}

VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class Check(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errs, self.ids, self.refs = [], [], [], []
        self._in_script = self._buf = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a: self.ids.append(a["id"])
        for k in ("src", "href"):
            v = a.get(k)
            if v and not v.startswith(("http", "data:", "#", "mailto:", "tel:", "javascript:")):
                self.refs.append((k, v))
        if tag == "script":
            self._in_script, self._buf = True, []
        if tag not in VOID: self.stack.append((tag, self.getpos()))
    def handle_startendtag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a: self.ids.append(a["id"])
        for k in ("src", "href"):
            v = a.get(k)
            if v and not v.startswith(("http", "data:", "#", "mailto:", "tel:", "javascript:")):
                self.refs.append((k, v))
    def handle_endtag(self, tag):
        if tag == "script" and self._in_script:
            self._in_script = False; self._buf = None
            if self.stack and self.stack[-1][0] == "script": self.stack.pop()
            return
        if tag in VOID: return
        if not self.stack:
            self.errs.append(f"</{tag}> sin apertura en {self.getpos()}"); return
        if self.stack[-1][0] == tag:
            self.stack.pop(); return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for t, pos in self.stack[i+1:]:
                    self.errs.append(f"queda <{t}> abierto al cerrar </{tag}> ({pos[0]}:{pos[1]})")
                del self.stack[i:]; break
        else:
            self.errs.append(f"</{tag}> inesperado en {self.getpos()}")
    def handle_data(self, data):
        if self._in_script and self._buf is not None: self._buf.append(data)

def check_html(path):
    html = open(path, encoding="utf-8-sig").read()
    p = Check(); p.feed(html); p.close()
    errs = list(p.errs)
    for tag, pos in p.stack:
        errs.append(f"queda <{tag}> abierto al final del archivo ({pos[0]}:{pos[1]})")
    dup = sorted({i for i in p.ids if p.ids.count(i) > 1})
    if dup: errs.append("ids duplicados: " + ", ".join(dup))
    missing = []
    for kind, ref in p.refs:
        if ref.startswith("//"): continue
        pth = ref.split("?")[0].split("#")[0]
        if not pth: continue
        if pth.lstrip("/").startswith("api/"):
            continue
        if pth.startswith("/"):
            pth = pth.lstrip("/")
            full = os.path.join(ROOT, pth)
        else:
            full = os.path.normpath(os.path.join(os.path.dirname(path), pth))
        if not os.path.exists(full):
            missing.append(f"{kind}:{pth}")
    return errs, missing

def main():
    report = {"json": {}, "html": {}}
    # --- JSON (con detección de claves duplicadas)
    class Dup(dict):
        pass

    def hook(pairs):
        d = Dup()
        for k, v in pairs:
            if k in d:
                d["__dup__"] = d.get("__dup__", 0) + 1
            d[k] = v
        return d

    total, bad, dupes = 0, [], 0
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in sorted(fn):
            if not f.endswith(".json"): continue
            total += 1
            try:
                o = json.load(open(os.path.join(dp, f), encoding="utf-8-sig"), object_pairs_hook=hook)
                if isinstance(o, dict) and o.get("__dup__"):
                    dupes += 1
            except Exception as e:
                bad.append(os.path.relpath(os.path.join(dp, f), ROOT) + " :: " + str(e))
    report["json"] = {"total": total, "invalidos": len(bad), "con_claves_duplicadas": dupes, "detalle": bad}

    # --- HTML (Madre y App, más todas las páginas de la raíz)
    targets = [os.path.join(ROOT, "madre", "app.html"), os.path.join(ROOT, "app", "index.html")]
    for base, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            if f.endswith((".html", ".htm")):
                targets.append(os.path.join(base, f))
    for t in sorted(set(targets)):
        rel = os.path.relpath(t, ROOT)
        errs, missing = check_html(t)
        if errs or missing:
            report["html"][rel] = {"errores": errs, "faltan_referencias": missing}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ok = not report["json"]["invalidos"] and not report["html"]
    print("\nRESULTADO:", "OK" if ok else "REVISAR")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())