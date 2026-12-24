#!/usr/bin/env python3
"""Verifica JSON de datos de Hubie y cuenta entidades. Salida legible para resumen."""
import json, os, sys, hashlib, datetime

ROOT = r"C:/Users/julii/hubie"
LEG = os.path.join(ROOT, "data", "backup", "legados")
CAT = os.path.join(ROOT, "assets", "catalog.json")

ARCHIVOS = {
    "suites.json": os.path.join(LEG, "suites.json"),
    "tools.json": os.path.join(LEG, "tools.json"),
    "tools_extras.json": os.path.join(LEG, "tools_extras.json"),
    "servicios.json": os.path.join(LEG, "servicios.json"),
    "extras.json": os.path.join(LEG, "extras.json"),
    "insumos.json": os.path.join(LEG, "insumos.json"),
    "reglas-cobro.json": os.path.join(LEG, "reglas-cobro.json"),
}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

def lista(d):
    """Devuelve la lista de entidades de un JSON, sea array o objeto con clave única."""
    if isinstance(d, list):
        return d
    if isinstance(d, dict):
        for k in ("suites", "tools", "extras", "servicios", "insumos", "reglas",
                  "reglas-cobro", "items", "data", "catalog"):
            if isinstance(d.get(k), list):
                return d[k]
    return None

def ids(d, lista_items):
    ids = []
    for it in lista_items:
        if isinstance(it, dict):
            for k in ("id", "slug", "clave", "code", "sku"):
                if isinstance(it.get(k), str) and it[k]:
                    ids.append(it[k])
                    break
            else:
                ids.append(json.dumps(it, ensure_ascii=False)[:80])
    return ids

print("=" * 78)
print("VERIFICACION DE JSON DE DATOS — Hubie SaaS")
print("=" * 78)

falhas = 0
res = {}
for nombre, ruta in ARCHIVOS.items():
    if not os.path.exists(ruta):
        print(f"[X] {nombre:22} AUSENTE  ({ruta})")
        falhas += 1
        res[nombre] = None
        continue
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        print(f"[X] {nombre:22} JSON INVALIDO: {e}")
        falhas += 1
        res[nombre] = None
        continue
    items = lista(d)
    if items is None:
        print(f"[!] {nombre:22} valido configuracion sin lista (clave: {list(d.keys()) if isinstance(d, dict) else type(d).__name__})")
        res[nombre] = None
        continue
    dup = len(ids(d, items)) - len(set(ids(d, items)))
    estado = "OK" if dup == 0 else f"OK con {dup} duplicado(s)"
    print(f"[{'OK' if dup == 0 else '!!'}] {nombre:22} {len(items):3} entidades  {os.path.getsize(ruta):>6}B  {estado}")
    res[nombre] = {"n": len(items), "dup": dup, "bytes": os.path.getsize(ruta)}

print("-" * 78)
print("CATALOGO VIGENTE (assets/catalog.json)")
if os.path.exists(CAT):
    d = json.load(open(CAT, encoding="utf-8"))
    print(f"  version={d.get('version')}  complete={d.get('complete')}  sha256={sha256(CAT)[:16]}...")
    for clave in ("suites", "tools", "extras", "reglas", "servicios", "insumos"):
        v = d.get(clave)
        if isinstance(v, list):
            print(f"  {clave:12} {len(v):3}")
        elif v is not None:
            print(f"  {clave:12} {v}")
    tools = d.get("tools") or []
    precio = 0
    for t in tools:
        if isinstance(t, dict):
            for p in ("precio", "price", "precio_mxn", "costo"):
                v = t.get(p)
                if isinstance(v, (int, float)) and v:
                    precio += 1
                    break
    print(f"  tools con precio: {precio}  |  sin precio (incluidas): {len(tools) - precio}")
    print(f"  suites: {len(d.get('suites') or [])}  |  extras: {len(d.get('extras') or [])}  |  reglas: {len(d.get('reglas') or [])}")
else:
    print("  [X] AUSENTE")
    falhas += 1

print("-" * 78)
print(f"TOTAL ARCHIVOS LEGADOS: {len(ARCHIVOS)}   FALLOS: {falhas}")

# Copias diarias de catalogo
print("-" * 78)
print("COPIAS DIARIAS DE CATALOGO")
dias = []
base = sha256(CAT) if os.path.exists(CAT) else None
if base:
    bdir = os.path.join(ROOT, "data", "backup")
    for f in sorted(os.listdir(bdir)):
        if f.endswith("_catalog.json"):
            p = os.path.join(bdir, f)
            try:
                same = sha256(p) == base
            except Exception:
                same = False
            dias.append((f, os.path.getsize(p), same))
            print(f"  {f:40} {os.path.getsize(p):>6}B  {'igual al vigente' if same else 'DISTINTO'}")
print(f"  {len(dias)} copias, todas idénticas: {all(x[2] for x in dias) if dias else 'n/a'}")

print("=" * 78)
print(f"RESULTADO: {'TODO OK' if falhas == 0 else str(falhas) + ' FALLO(S)'}")
sys.exit(0 if falhas == 0 else 1)