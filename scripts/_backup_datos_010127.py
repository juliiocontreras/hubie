import json, os, hashlib, datetime, sys

ROOT = "C:/Users/julii/hubie"
DUP = []


def hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            DUP.append(k)
        d[k] = v
    return d


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=hook)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def size(path):
    return os.path.getsize(path)


# ---- 1. scan every JSON in the repo ----
SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".slim", ".pytest_cache"}
json_files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for fn in filenames:
        if fn.endswith(".json"):
            json_files.append(os.path.join(dirpath, fn))
json_files.sort()

valid, invalid = [], []
for p in json_files:
    try:
        load(p)
        valid.append(p)
    except Exception as e:
        invalid.append((p, str(e)))

# ---- 2. live catalog ----
CAT = os.path.join(ROOT, "worker/public/assets/catalog.json")
cat = load(CAT)
suites = len(cat.get("suites", []))
tools = len(cat.get("tools", []))
extras = len(cat.get("extras", []))
rules_obj = cat.get("rules", {})
reglas = len(rules_obj) if isinstance(rules_obj, dict) else 0

cat_ids = {}
for key in ("suites", "tools", "extras"):
    for item in cat.get(key, []):
        if isinstance(item, dict) and "id" in item:
            cat_ids.setdefault(item["id"], []).append(key)
dup_ids = {k: v for k, v in cat_ids.items() if len(v) > 1}

# orphan references inside suites (tools referenced by suites must exist)
tool_ids = {t["id"] for t in cat.get("tools", []) if isinstance(t, dict) and "id" in t}
orphans = sorted({ref for s in cat.get("suites", []) if isinstance(s, dict)
                  for ref in (s.get("tools") or []) if ref not in tool_ids})

# ---- 3. legacy config files ----
LEG = os.path.join(ROOT, "data/backup/legados")
LEGACY_FILES = ["suites.json", "tools.json", "tools_extras.json", "servicios.json",
               "extras.json", "insumos.json", "reglas-cobro.json"]
legacy_counts = {}
legacy_sha = {}
legacy_missing = []
for fn in LEGACY_FILES:
    p = os.path.join(LEG, fn)
    if not os.path.exists(p):
        legacy_missing.append(fn)
        continue
    data = load(p)
    if isinstance(data, list):
        legacy_counts[fn.replace(".json", "")] = len(data)
    elif isinstance(data, dict):
        for key in ("suites", "tools", "extras", "insumos", "reglas", "items", "data", "catalog"):
            if isinstance(data.get(key), list):
                legacy_counts[fn.replace(".json", "")] = len(data[key])
                break
        else:
            legacy_counts[fn.replace(".json", "")] = len(data)
    legacy_sha[fn] = sha(p)

# ---- 4. today's snapshot ----
SNAP = os.path.join(ROOT, "data/backup/2027-01-01")
snap_files = sorted(f for f in os.listdir(SNAP) if f.endswith(".json")) if os.path.isdir(SNAP) else []
snap_mismatches = []
for fn in snap_files:
    if fn in ("catalog-worker.json",):
        continue
    a = os.path.join(SNAP, fn)
    b = os.path.join(LEG, fn)
    if os.path.exists(b) and sha(a) != sha(b):
        snap_mismatches.append(fn)
catalog_snap = os.path.join(SNAP, "catalog.json")
catalog_root = os.path.join(ROOT, "data/backup/2027-01-01_catalog.json")
catalog_cmp = {"assets_local": sha(os.path.join(ROOT, "assets/catalog.json")),
               "worker_public": sha(CAT),
               "snapshot_dir": sha(catalog_snap) if os.path.exists(catalog_snap) else None,
               "snapshot_root": sha(catalog_root) if os.path.exists(catalog_root) else None}
catalog_distinct = {v for v in catalog_cmp.values() if v}

# ---- 5. critical files ----
critical = {
    "worker/public/assets/catalog.json": CAT,
    "assets/catalog.json": os.path.join(ROOT, "assets/catalog.json"),
    "data/backup/legados/suites.json": os.path.join(LEG, "suites.json"),
    "data/backup/legados/tools.json": os.path.join(LEG, "tools.json"),
    "data/backup/legados/tools_extras.json": os.path.join(LEG, "tools_extras.json"),
    "data/backup/legados/servicios.json": os.path.join(LEG, "servicios.json"),
    "data/backup/legados/extras.json": os.path.join(LEG, "extras.json"),
    "data/backup/legados/insumos.json": os.path.join(LEG, "insumos.json"),
    "data/backup/legados/reglas-cobro.json": os.path.join(LEG, "reglas-cobro.json"),
}
missing_critical = [k for k, p in critical.items() if not os.path.exists(p)]

# ---- 6. output ----
now = datetime.datetime.now()
out = {
    "fecha": "2027-01-01",
    "hora_cdmx": now.strftime("%H:%M"),
    "hora_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M"),
    "estado": "OK" if not invalid and not missing_critical else "REVISAR",
    "json_totales": len(json_files),
    "json_validos": len(valid),
    "invalidos": [{"ruta": os.path.relpath(p, ROOT), "error": e} for p, e in invalid],
    "claves_duplicadas": len(DUP),
    "catalogo": {
        "version": cat.get("version"),
        "complete": cat.get("complete"),
        "suites": suites,
        "tools": tools,
        "extras": extras,
        "reglas": reglas,
        "ids_duplicados": dup_ids,
        "refs_huerfanas": orphans,
        "sha": sha(CAT),
    },
    "catalogo_copias": catalog_cmp,
    "copias_divergentes": len(catalog_distinct) - 1,
    "legados": {k: {"entidades": v, "sha": legacy_sha.get(k + ".json", "")} for k, v in legacy_counts.items()},
    "legados_faltantes": legacy_missing,
    "snapshot_json": len(snap_files),
    "snapshot_divergentes_legados": snap_mismatches,
    "faltan_criticos": missing_critical,
}
out_path = os.path.join(ROOT, "data/backup/verificacion_datos_010127_1049.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print("JSON totales:", len(json_files), "validos:", len(valid), "invalidos:", len(invalid))
print("Claves duplicadas:", len(DUP))
print("Catalogo v%s: suites=%d tools=%d extras=%d reglas=%d sha=%s" % (
    cat.get("version"), suites, tools, extras, reglas, sha(CAT)[:16]))
print("Ids duplicados:", dup_ids, "| refs huérfanas:", orphans)
print("Legados:", legacy_counts)
print("Snapshot JSON:", len(snap_files), "| divergencias vs legados:", snap_mismatches)
print("Copias catálogo distintas:", len(catalog_distinct) - 1, catalog_cmp)
print("Faltan críticos:", missing_critical)
print("Estado:", out["estado"])
print("Escrito:", out_path)