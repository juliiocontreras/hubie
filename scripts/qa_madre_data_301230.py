import json, os, re, sys

ROOT = r"C:/Users/julii/hubie"
DAY = os.path.join(ROOT, "data", "backup", "2026-12-30")

def load(p):
    return json.load(open(p, encoding="utf-8-sig"))

tools = load(os.path.join(DAY, "tools.json"))
extras = load(os.path.join(DAY, "tools_extras.json"))
suites = load(os.path.join(DAY, "suites.json"))

print("=== TOOLS (30) ===")
for t in tools:
    print(f"  {t.get('id'):<28} | {t.get('name') or t.get('title') or '':<40} | {t.get('category') or ''}")

print("\n=== SUITES (14) ===")
for s in suites:
    print(f"  {s.get('id'):<28} | {s.get('name') or s.get('title') or ''}")

print("\n=== REFERENCIAS suite->tools ===")
allrefs = set()
for s in suites:
    for k, v in s.items():
        if "tool" in k.lower():
            if isinstance(v, str):
                allrefs.add(v)
            elif isinstance(v, list):
                allrefs.update(x for x in v if isinstance(x, str))
print("refs distintas:", len(allrefs))
print("tools:", len(tools), "extras:", len(extras))
missing = sorted(r for r in allrefs if r not in {t.get('id') for t in tools} and r not in {t.get('id') for t in extras})
print("no resueltas:", missing if missing else "NINGUNA")
print("tools no usadas:", sorted({t.get('id') for t in tools} - allrefs))

print("\n=== madre/app.html vistas ===")
html = open(os.path.join(ROOT, "madre", "app.html"), encoding="utf-8-sig").read()
views = sorted(set(re.findall(r'data-view="([^"]+)"', html)))
print(views)

print("\n=== app/index.html módulos esperados ===")
app = open(os.path.join(ROOT, "app", "index.html"), encoding="utf-8-sig").read()
print("secciones:", sorted(set(re.findall(r'id="([a-z-]+)"\s+class="section"', app))))

print("\n=== referencias a JS en madre/app.html ===")
for m in sorted(set(re.findall(r'(?:src|href)="([^"]+\.(?:js|css))"', html))):
    p = m.lstrip("/")
    print(f"  {'OK ' if os.path.exists(os.path.join(ROOT, p)) else 'FALTA'} {m}")

print("\n=== referencias a JS en app/index.html ===")
apphtml = os.path.join(ROOT, "app", "index.html")
for m in sorted(set(re.findall(r'(?:src|href)="([^"]+\.(?:js|css))"', open(apphtml, encoding="utf-8-sig").read()))):
    p = m.lstrip("/")
    print(f"  {'OK ' if os.path.exists(os.path.join(ROOT, p)) else 'FALTA'} {m}")