import os, re, subprocess, tempfile, sys, json

ROOT = "C:/Users/julii/hubie"
SKIP = {"node_modules", ".git", "__pycache__", ".pytest_cache"}
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class P:
    def __init__(self):
        self.stack=[]; self.errs=[]; self.ids=[]; self._in=False; self._buf=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if "id" in a: self.ids.append(a["id"])
        if tag=="script": self._in=True; self._buf=[]
        if tag not in VOID: self.stack.append((tag, self.getpos()))
    def handle_startendtag(self, tag, attrs):
        a=dict(attrs)
        if "id" in a: self.ids.append(a["id"])
    def handle_endtag(self, tag):
        if tag=="script" and self._in:
            self._in=False; self._buf=None
            if self.stack and self.stack[-1][0]=="script":
                self.stack.pop()
            return
        if tag in VOID: return
        if not self.stack:
            self.errs.append(f"</{tag}> sin apertura {self.getpos()}"); return
        if self.stack[-1][0]==tag: self.stack.pop(); return
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                for t,pos in self.stack[i+1:]:
                    self.errs.append(f"queda <{t}> abierto al cerrar </{tag}> ({pos[0]}:{pos[1]})")
                del self.stack[i:]; break
        else:
            self.errs.append(f"</{tag}> inesperado {self.getpos()}")
    def handle_data(self, data):
        if self._in and self._buf is not None: self._buf.append(data)

from html.parser import HTMLParser

class C(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.p=P(); self.scripts=[]
        self.p.getpos = self.getpos
    def handle_starttag(self, tag, attrs):
        self.p.handle_starttag(tag, attrs)
        if tag=="script": self._in_script=True; self._buf=[]
    def handle_startendtag(self, tag, attrs):
        self.p.handle_startendtag(tag, attrs)
    def handle_endtag(self, tag):
        self.p.handle_endtag(tag)
        if tag=="script" and getattr(self,"_in_script",False):
            self.scripts.append("".join(self._buf)); self._in_script=False
    def handle_data(self, data):
        self.p.handle_data(data)
        if getattr(self,"_in_script",False): self._buf.append(data)

html_files=[]; js_files=[]
for base, dirs, fs in os.walk(ROOT):
    dirs[:]=[d for d in dirs if d not in SKIP]
    for fn in fs:
        p=os.path.join(base,fn)
        if fn.endswith(".html"): html_files.append(p)
        elif fn.endswith((".js",".mjs")): js_files.append(p)

def check_html(path):
    s=open(path,encoding="utf-8",errors="replace").read()
    c=C()
    try:
        c.feed(s); c.close()
    except Exception as e:
        return [f"parseo: {e}"]
    out=list(c.p.errs)
    for t,pos in c.p.stack:
        out.append(f"<{t}> sin cerrar ({pos[0]}:{pos[1]})")
    dupes={i for i in c.p.ids if c.p.ids.count(i)>1}
    if dupes: out.append(f"id duplicados: {sorted(dupes)[:8]}")
    if not s.lower().lstrip().startswith("<!doctype html>"): out.append("sin DOCTYPE")
    if not re.search(r"</html>\s*$", s, re.I): out.append("sin </html> final")
    # referencias locales a assets (sin tocar rutas de API/app)
    refs=set(re.findall(r'(?:href|src)=["\'](?!#|data:|https?:|mailto:|tel:)([^"#]+)', s, re.I))
    root=os.path.join(ROOT,"worker","public")
    missing=[]
    for r in sorted(refs):
        clean=r.split("?")[0].split("#")[0]
        if clean.startswith("/api/") or clean in ("/app/","/app/?demo=1"):
            continue
        target=clean.lstrip("/") if clean.startswith("/") else os.path.join(os.path.dirname(path),clean)
        if not os.path.exists(os.path.join(root,target)):
            missing.append(r)
    if missing: out.append(f"rutas locales inexistentes: {missing[:6]}")
    return out

def check_js(body):
    with tempfile.NamedTemporaryFile("w",suffix=".js",delete=False,encoding="utf-8") as tf:
        tf.write(body); tmp=tf.name
    try:
        r=subprocess.run(["node","--check",tmp],capture_output=True,text=True)
        return [] if r.returncode==0 else [r.stderr.strip().splitlines()[0][:300]]
    finally:
        os.unlink(tmp)

report={"html":[], "js":[]}
n=0
for p in sorted(html_files):
    rel=os.path.relpath(p,ROOT)
    if rel.replace("\\", "/").startswith("presentaciones/"):  # artefactos de sesión, fuera del alcance
        continue
    n+=1
    probs=check_html(p)
    if probs: report["html"].append({"archivo":rel,"problemas":probs})
print(f"HTML fuera de presentaciones: {n} | con problemas: {len(report['html'])}")
for e in report["html"][:25]:
    print(" -", e["archivo"], "::", "; ".join(e["problemas"][:3]))

jtotal=0; jbad=0
for p in sorted(js_files):
    rel=os.path.relpath(p,ROOT)
    jtotal+=1
    try:
        r=subprocess.run(["node","--check",p],capture_output=True,text=True)
        if r.returncode!=0:
            jbad+=1
            print(" JS ERROR:", rel, "::", (r.stderr.strip().splitlines() or [""])[0][:250])
    except FileNotFoundError:
        print(" node no disponible"); break
print(f"JS/MJS: {jtotal} | errores: {jbad}")
print("RESULTADO:", "OK" if not report["html"] and jbad==0 else "REVISAR")