import os, re, json

ROOT = r"C:\Users\julii\hubie"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids=set(); self.anchors=[]; self.ld=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if 'id' in d: self.ids.add(d['id'])
        if tag=='a' and d.get('href','').startswith('#'):
            self.anchors.append(d['href'])
        if tag=='script' and 'application/ld+json' in (d.get('type') or ''):
            self.ld.append(d.get('data-src') or '')
    def handle_data(self,data):
        pass

bad=0; total=0
for dp,dn,fn in os.walk(ROOT):
    dn[:]=[d for d in dn if d not in ("node_modules",".git","__pycache__",".pytest_cache")]
    for f in fn:
        if not f.endswith(".html"): continue
        p=os.path.join(dp,f); rel=os.path.relpath(p,ROOT)
        src=open(p,encoding="utf-8").read()
        parser=P(); parser.feed(src)
        for a in parser.anchors:
            total+=1
            if a!="#" and a[1:] not in parser.ids:
                print(f"ANCHOR_HUECO {rel} -> {a}"); bad+=1
        # JSON-LD blocks
        for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', src, re.S|re.I):
            total+=1
            try:
                json.loads(m.group(1))
            except Exception as e:
                print(f"JSONLD_INVALIDO {rel}: {e}"); bad+=1
print(f"Enlaces a anclas + bloques JSON-LD verificados: {total}; problemas: {bad}")