#!/usr/bin/env python3
"""Verificación diaria de datos Hubie SaaS. Escribe data/backup/<fecha>_verif.json."""
import json, os, sys, hashlib, datetime, glob
from datetime import timezone
try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("America/Mexico_City")
except Exception:
    TZ = timezone(-6 * 3600)
from collections import Counter

ROOT = "C:/Users/julii/hubie"
FILES = [
    "assets/catalog.json",
    "worker/public/assets/catalog.json",
] + sorted(glob.glob("data/backup/*_catalog.json"))
LEGADOS = ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
           "extras.json", "insumos.json", "reglas-cobro.json"]

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def count_catalog(d):
    return {
        "suites": len(d.get("suites", [])),
        "tools": len(d.get("tools", [])),
        "extras": len(d.get("extras", [])),
        "reglas": len(d.get("rules", d.get("reglas", {}) or {})),
        "servicios": len(d.get("servicios", [])),
        "insumos": len(d.get("insumos", [])),
        "complete": d.get("complete"),
        "version": d.get("version"),
    }

def count_legado(name):
    d = json.load(open(os.path.join(ROOT, "data/backup/legados", name), encoding="utf-8"))
    if isinstance(d, list):
        return len(d)
    if isinstance(d, dict):
        return len(d)
    return 0

out = {"fecha_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
       "fecha_cdmx": datetime.datetime.now(ZoneInfo("America/Mexico_City")).strftime("%Y-%m-%d %H:%M CDMX")}
out["json"] = []
problems = []
catalog_paths = [ROOT + "/" + p for p in FILES]
legado_paths = [ROOT + "/data/backup/legados/" + n for n in LEGADOS]
all_json = catalog_paths + legado_paths
for p in all_json:
    if not os.path.exists(p):
        problems.append("faltante: " + p)
        out["json"].append({"archivo": p, "ok": False, "error": "no existe"})
        continue
    try:
        d = json.load(open(p, encoding="utf-8"))
        out["json"].append({"archivo": p, "ok": True, "bytes": os.path.getsize(p), "sha256": sha(p)})
    except Exception as e:
        problems.append("inválido: %s (%s)" % (p, e))
        out["json"].append({"archivo": p, "ok": False, "error": str(e)})

# estructura del catálogo vivo (referenciado por los primeros 3)
live = json.load(open(ROOT + "/assets/catalog.json", encoding="utf-8"))
out["catalog"] = count_catalog(live)
out["legados"] = {n: count_legado(n) for n in LEGADOS}

# duplicados en catálogo
dupes = []
for key, idk in (("suites", "id"), ("tools", "id"), ("extras", "id")):
    ids = [r.get(idk) for r in live.get(key, []) if r.get(idk)]
    c = Counter(ids)
    dupes += [f"{key}:{k}" for k, v in c.items() if v > 1]
out["duplicados"] = dupes

# referencias huérfanas
sup = {r.get("id") for r in live.get("suites", [])}
orphan = []
for r in live.get("tools", []):
    sid = r.get("suiteId")
    if sid and sid not in sup:
        orphan.append("tool %s -> suite %s" % (r.get("id"), sid))
out["huérfanas"] = orphan

out["problemas"] = problems
out["ok"] = len(problems) == 0 and not dupes and not orphan
out["sha_catalog"] = sha(ROOT + "/assets/catalog.json")
out["catalog_iguales"] = len({sha(p) for p in catalog_paths}) == 1

os.makedirs(ROOT + "/data/backup", exist_ok=True)
dest = ROOT + "/data/backup/" + datetime.datetime.now(TZ).strftime("%Y-%m-%d") + "_verificacion.json"
json.dump(out, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({k: v for k, v in out.items() if k != "json"}, ensure_ascii=False, indent=2))
print("archivos:", len(out["json"]), "problemas:", problems)