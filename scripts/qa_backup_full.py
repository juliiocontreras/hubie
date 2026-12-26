import json, os, hashlib, datetime
from collections import Counter

ROOT = r"C:\Users\julii\hubie"
os.chdir(ROOT)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def now():
    utc = datetime.datetime.now(datetime.timezone.utc)
    cdmx = utc - datetime.timedelta(hours=6)
    return utc.strftime("%Y-%m-%d %H:%M UTC"), cdmx.strftime("%Y-%m-%d %H:%M CDMX")

utc_s, cdmx_s = now()

# --- all JSON in repo ---
all_json = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "__pycache__", ".pytest_cache")]
    for fn in filenames:
        if fn.lower().endswith(".json"):
            all_json.append(os.path.join(dirpath, fn))
invalid = []
parsed = {}
for p in all_json:
    try:
        with open(p, encoding="utf-8") as f:
            parsed[p] = json.load(f)
    except Exception as e:
        invalid.append({"archivo": p.replace(ROOT + os.sep, ""), "error": str(e)})

# --- catalog ---
cat_path = os.path.join(ROOT, "assets", "catalog.json")
cat = parsed.get(cat_path)
catalog = {"version": None, "complete": None, "suites": None, "tools": None,
           "extras": None, "reglas": None, "sha256": None}
if cat:
    catalog = {
        "version": cat.get("version"),
        "complete": cat.get("complete"),
        "suites": len(cat.get("suites", [])),
        "tools": len(cat.get("tools", [])),
        "extras": len(cat.get("extras", [])),
        "reglas": len(cat.get("rules", {})),
        "sha256": sha(cat_path),
    }
cat_ids = []
if cat:
    for t in cat.get("suites", []) + cat.get("tools", []) + cat.get("extras", []):
        cat_ids.append(t["id"])

# --- legados ---
leg_dir = os.path.join(ROOT, "data", "backup", "legados")
legados = {}
leg_sha = {}
if os.path.isdir(leg_dir):
    for f in sorted(os.listdir(leg_dir)):
        if f.endswith(".json"):
            p = os.path.join(leg_dir, f)
            d = parsed.get(p)
            if d is None:
                continue
            legados[f[:-5]] = len(d)
            leg_sha[f] = sha(p)

# --- snapshot del dia ---
snap_dir = os.path.join(ROOT, "data", "backup", "2026-12-26")
snap = {"dir": snap_dir, "archivos": [], "legados_identes": [], "catalogo_idente": None,
        "manifest": {"presente": False, "entradas": None, "ok": None}}
if os.path.isdir(snap_dir):
    snap["archivos"] = sorted(os.listdir(snap_dir))
    for f in sorted(os.listdir(snap_dir)):
        if f.endswith(".json") and f != "manifest.json":
            p = os.path.join(snap_dir, f)
            if f in leg_sha and sha(p) == leg_sha[f]:
                snap["legados_identes"].append(f)
    cat_snap = os.path.join(snap_dir, "catalog.json")
    if os.path.exists(cat_snap) and cat and sha(cat_snap) == catalog["sha256"]:
        snap["catalogo_idente"] = True
    man = os.path.join(snap_dir, "manifest.json")
    if os.path.exists(man):
        m = json.load(open(man, encoding="utf-8"))
        snap["manifest"] = {"presente": True, "entradas": len(m.get("archivos", [])),
                            "ok": m.get("ok"), "errores": len(m.get("errores", []))}
        # re-verify each entry's sha/bytes
        bad = []
        for e in m.get("archivos", []):
            p = os.path.join(snap_dir, e["destino"])
            if not os.path.exists(p) or sha(p) != e["sha256"] or os.path.getsize(p) != e["bytes"]:
                bad.append(e["destino"])
        snap["manifest"] = dict(snap["manifest"], **{"coincide_sha_bytes": (len(bad) == 0),
                                                    "descrepan": bad})

# --- copias del catalog con el mismo SHA ---
copias = []
for p, d in parsed.items():
    if isinstance(d, dict) and d.get("version") == 3 and "suites" in d and "tools" in d:
        if sha(p) == catalog["sha256"]:
            copias.append(p.replace(ROOT + os.sep, "").replace("\\", "/"))

# --- referencias cruzadas (legados) ---
todo_tools = {}
for name in ("tools.json", "tools_extras.json"):
    p = os.path.join(leg_dir, name)
    if p in parsed:
        for t in parsed[p]:
            todo_tools[t["id"]] = name
fantasmas = []
for s in parsed.get(os.path.join(leg_dir, "suites.json"), []):
    for t in s.get("tools", []):
        if t not in todo_tools:
            fantasmas.append({"suite": s["id"], "tool": t})
dup_ids = [i for i, c in Counter([t["id"] for n in ("tools.json", "tools_extras.json")
                                 for t in parsed.get(os.path.join(leg_dir, n), [])]).items() if c > 1]

problemas = []
if invalid:
    problemas.append(f"{len(invalid)} JSON inválidos")
if not cat:
    problemas.append("assets/catalog.json ausente o inválido")
if cat and catalog["sha256"] != "51e3436ad3b5cf351b78847853c1607cc56faa612f6b2f8fb15f128b6a68f08e":
    problemas.append("SHA del catálogo cambió respecto al snapshot del día")
if snap["manifest"].get("ok") is not True:
    problemas.append("manifest del snapshot no ok")
if len(snap["legados_identes"]) != 7:
    problemas.append(f"snapshot no idéntico en {7 - len(snap['legados_identes'])} legados")
if fantasmas:
    problemas.append(f"{len(fantasmas)} referencias huérfanas en suites.json")
if dup_ids:
    problemas.append(f"IDs duplicados en legados: {dup_ids}")

verif = {
    "fecha_utc": utc_s,
    "fecha_cdmx": cdmx_s,
    "tipo": "verificacion_datos",
    "estado": "OK" if not problemas else "REVISAR",
    "json_repo": {"total": len(all_json), "validos": len(all_json) - len(invalid),
                  "invalidos": invalid},
    "catalogo": catalog,
    "legados": legados,
    "snapshot_dia": {
        "dir": "data/backup/2026-12-26",
        "archivos": snap["archivos"],
        "legados_identes": snap["legados_identes"],
        "catalogo_idente": snap["catalogo_idente"],
        "manifest": snap["manifest"],
    },
    "copias_catalogo_ok": copias,
    "referencias_huerfanas": fantasmas,
    "ids_duplicados_legados": dup_ids,
    "problemas": problemas,
    "ok": not problemas,
}

out = os.path.join(ROOT, "data", "backup", f"verificacion_datos_{datetime.datetime.now().strftime('%H%M')}.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(verif, f, ensure_ascii=False, indent=2)

print(json.dumps({k: verif[k] for k in ("fecha_utc", "estado", "ok")}, ensure_ascii=False))
print("json_repo:", verif["json_repo"]["total"], "totales /", verif["json_repo"]["validos"], "válidos")
print("catalogo:", catalog["version"], "| suites", catalog["suites"], "| tools", catalog["tools"],
      "| extras", catalog["extras"], "| reglas", catalog["reglas"], "| sha", catalog["sha256"][:16])
print("legados:", legados)
print("snapshot archivos:", len(snap["archivos"]), "| legados idénticos:", len(snap["legados_identes"]),
      "| catalogo idéntico:", snap["catalogo_idente"], "| manifest:", snap["manifest"])
print("copias catalogo:", len(copias))
print("referencias huérfanas:", len(fantasmas), "| duplicados legados:", dup_ids)
print("problemas:", problemas if problemas else "ninguno")
print("registro:", out.replace(ROOT + os.sep, ""))
