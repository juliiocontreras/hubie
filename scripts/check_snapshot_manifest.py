import json, hashlib, os, sys

root = "C:/Users/julii/hubie/data/backup/2026-12-26"
m = json.load(open(os.path.join(root, "manifest.json"), encoding="utf-8"))
desv = []
for a in m.get("archivos", []):
    p = os.path.join(root, a["destino"])
    if not os.path.exists(p):
        desv.append(("faltante", a["destino"]))
        continue
    b = open(p, "rb").read()
    if len(b) != a.get("bytes") or hashlib.sha256(b).hexdigest() != a.get("sha256"):
        desv.append(("desvio", a["destino"]))
print("archivos:", len(m.get("archivos", [])), "| desviaciones:", desv if desv else "ninguna")
print("tipo:", m.get("tipo"), "| fecha_utc:", m.get("fecha_utc"))