import json, hashlib, os

ROOT = r"C:\Users\julii\hubie"
cat = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
print("catalog.complete:", cat.get("complete"))
print("version:", cat.get("version"))
print("suites:", len(cat.get("suites", [])))
print("tools:", len(cat.get("tools", [])))
print("extras:", len(cat.get("extras", [])))
print("reglas:", len(cat.get("rules", [])))
print("sha256:", hashlib.sha256(open(os.path.join(ROOT, "assets/catalog.json"), "rb").read()).hexdigest()[:16])

copias = []
for dp, dn, fn in os.walk(os.path.join(ROOT, "worker/public/assets")):
    for f in fn:
        if f == "catalog.json":
            p = os.path.join(dp, f)
            copias.append((os.path.relpath(p, ROOT), hashlib.sha256(open(p, "rb").read()).hexdigest()))
base = hashlib.sha256(open(os.path.join(ROOT, "assets/catalog.json"), "rb").read()).hexdigest()
print("copias catalog.json:", len(copias), "idénticas:", all(h == base for _, h in copias))