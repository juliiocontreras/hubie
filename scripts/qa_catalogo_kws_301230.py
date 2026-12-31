import json, os
from collections import Counter

ROOT = r"C:/Users/julii/hubie"
d = json.load(open(os.path.join(ROOT, "assets/catalog.json"), encoding="utf-8"))
names = [t.get("name", "") for t in d["tools"]]
print("total tools:", len(names))
for kw in ["Analítica", "Analitica", "Export", "Actualiz", "Insumo", "Cotizador", "Marketplace", "Configuración", "Configuracion", "Facturación", "Punto de venta", "Ventas", "Productos", "Clientes"]:
    hits = [n for n in names if kw.lower() in n.lower()]
    print(kw, "->", hits[:6])
print("\ngrupos:")
c = Counter(t.get("group") for t in d["tools"])
for k, v in sorted(c.items(), key=lambda x: -x[1]):
    print(" ", k, v)