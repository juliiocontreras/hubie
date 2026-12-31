import os, re, sys, json, subprocess, tempfile, shutil
from html.parser import HTMLParser

ROOT = r"C:\Users\julii\hubie"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.errors=[]; self.ids={}; self.scripts=[]; self.assets=[]; self.inline=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if tag not in VOID:
            self.stack.append((tag,self.getpos()))
        if 'id' in d:
            self.ids.setdefault(d['id'],[]).append(self.getpos())
        if tag=="script" and d.get("src"):
            self.assets.append(d["src"])
        if tag=="script" and not d.get("src"):
            self.inline.append((self.getpos(), d.get("data-src")))
        if tag in ("link","script","img","source") :
            for k in ("href","src"):
                if k in d: self.assets.append(d[k])
    def handle_endtag(self, tag):
        if tag in VOID: return
        if not self.stack:
            self.errors.append(f"sobrante </{tag}> en {self.getpos()}"); return
        if self.stack[-1][0]==tag: self.stack.pop()
        else: self.errors.append(f"desalineado </{tag}> en {self.getpos()} (tope {self.stack[-1][0]})")

def local_exists(url):
    if url.startswith(("http://","https://","//","mailto:","tel:","data:")): return None
    u=url.split("#")[0].split("?")[0]
    if not u: return True
    if u.startswith("/"):
        p=os.path.join(ROOT, u.lstrip("/"))
    else:
        p=os.path.join(ROOT, u)
    return os.path.exists(p)

def check_html(path):
    src=open(path,encoding="utf-8").read()
    p=P(); p.feed(src)
    issues=[]
    if p.errors: issues.append("TAG:"+"; ".join(p.errors[:5]))
    if p.stack: issues.append("UNCLOSED:"+str([t for t,_ in p.stack][:5]))
    dup={k:v for k,v in p.ids.items() if len(v)>1}
    if dup: issues.append("DUP_IDS:"+str(list(dup)[:5]))
    missing=[]
    for a in p.assets:
        if a.startswith("#") or a.startswith(("http","//","mailto","tel","data")): continue
        if local_exists(a) is False: missing.append(a)
    if missing: issues.append("MISSING_ASSETS:"+str(missing[:6]))
    # inline JS syntax
    for pos,dsrc in p.inline:
        pass
    return issues, p

def inline_js(src):
    out=[]
    # Captura el atributo type para no ejecutar JSON-LD / importmap como JavaScript:
    # sin esto, todo bloque ld+json se reporta como error de sintaxis JS falso.
    for m in re.finditer(r"<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>", src, re.S|re.I):
        attrs, code = m.group(1), m.group(2)
        tm = re.search(r"\btype\s*=\s*[\"']([^\"']*)[\"']", attrs, re.I)
        ctype = (tm.group(1) if tm else "").lower().strip()
        if ctype and ("json" in ctype or ctype in ("importmap", "speculationrules")):
            continue
        if code.strip(): out.append(code)
    return out

def js_syntax(code, name):
    fd, tmp = tempfile.mkstemp(suffix=".mjs", dir=ROOT)
    os.close(fd)
    try:
        with open(tmp,"w",encoding="utf-8") as f: f.write(code)
        r=subprocess.run(["node","--check",tmp],capture_output=True,text=True)
        return (r.returncode==0, (r.stderr or r.stdout).strip().splitlines()[:4])
    finally:
        os.unlink(tmp)

def main():
    html_files=[]
    for dp,dn,fn in os.walk(ROOT):
        dn[:]=[d for d in dn if d not in ("node_modules",".git","__pycache__",".pytest_cache")]
        for f in fn:
            if f.endswith(".html"): html_files.append(os.path.join(dp,f))
    html_files.sort()
    print(f"HTML analizados: {len(html_files)}")
    total_issues=0
    for f in html_files:
        rel=os.path.relpath(f,ROOT)
        issues,p=check_html(f)
        src=open(f,encoding="utf-8").read()
        for i,code in enumerate(inline_js(src)):
            ok,err=js_syntax(code,f"{rel}#script{i+1}")
            if not ok:
                issues.append("JS_SYNTAX:"+str(err[:2]))
        if issues:
            total_issues+=len(issues)
            print(f"[!] {rel}")
            for x in issues: print("   ",x)
    print(f"\nHTML/JS con problemas: {total_issues}")

if __name__=="__main__":
    main()