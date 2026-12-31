"""QA respaldo 2026-12-31 — verificación independiente de datos críticos de Hubie."""
import hashlib
import json
import os
import sys
from collections import Counter

ROOT = r"C:\Users\julii\hubie"
EXCLUDE_DIRS = {"node_modules", ".git", ".slim", "__pycache__", ".pytest_cache"}


def walk_json():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            if fn.lower().endswith(".json"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def count_entities(data):
    """Cuenta entidades según forma estructural conocida."""
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        # claves que contienen listas de entidades
        for key in ("suites", "tools", "tools_extras", "servicios", "extras", "insumos", "reglas", "reglas_cobro"):
            if isinstance(data.get(key), list):
                return len(data[key])
        return len(data)
    return 0


def main():
    report = {"fecha_utc": "", "estado": "OK", "errores": [], "avisos": [], "detalle": {}}

    # 1) Todos los JSON del repo parseables, sin claves duplicadas
    files = walk_json()
    validos = 0
    invalidos = []
    dupes_claves = []
    for path in files:
        try:
            with open(path, encoding="utf-8") as f:
                txt = f.read()
            # detección de claves duplicadas (json.loads ignora la última)
            def hook(pairs):
                seen = set()
                for k, v in pairs:
                    if k in seen:
                        dupes_claves.append(f"{os.path.relpath(path, ROOT)}: '{k}'")
                    seen.add(k)
                return dict(pairs)
            json.loads(txt, object_pairs_hook=hook)
            validos += 1
        except Exception as e:
            invalidos.append(f"{os.path.relpath(path, ROOT)}: {e}")
    report["detalle"]["json_repo"] = {"total": len(files), "validos": validos, "invalidos": len(invalidos)}
    if invalidos:
        report["estado"] = "ERROR"
        report["errores"].extend(invalidos)
    if dupes_claves:
        report["aviso"] = f"Claves duplicadas detectadas en {len(dupes_claves)} archivo(s)"
        report["errores"].extend(dupes_claves[:20])

    # 2) Catálogo vigente (v3)
    cat_path = os.path.join(ROOT, "assets", "catalog.json")
    cat = json.load(open(cat_path, encoding="utf-8"))
    suites = cat.get("suites", [])
    tools = cat.get("tools", [])
    extras = cat.get("extras", [])
    reglas = cat.get("rules")
    reglas_list = reglas if isinstance(reglas, list) else []
    reglas_dict = reglas if isinstance(reglas, dict) else {}
    ids_s = {s["id"] for s in suites}
    ids_t = {t["id"] for t in tools}
    ids_e = {e["id"] for e in extras}
    dupes_s = [k for k, v in Counter(s["id"] for s in suites).items() if v > 1]
    dupes_t = [k for k, v in Counter(t["id"] for t in tools).items() if v > 1]
    dupes_e = [k for k, v in Counter(e["id"] for e in extras).items() if v > 1]
    refs_faltan = []
    for s in suites:
        for t in s.get("tools", []):
            if t not in ids_t:
                refs_faltan.append(f"{s['id']}.tools -> {t}")
    for s in suites:
        for e in s.get("extras", []) or []:
            if e not in ids_e:
                refs_faltan.append(f"{s['id']}.extras -> {e}")
    report["detalle"]["catalogo_vigente"] = {
        "version": cat.get("version"),
        "suites": len(suites),
        "tools": len(tools),
        "extras": len(extras),
        "reglas": len(reglas_list) + len(reglas_dict),
        "reglas_tipo": "dict" if isinstance(reglas, dict) else ("list" if isinstance(reglas, list) else "ausente"),
        "dupes_suites": dupes_s,
        "dupes_tools": dupes_t,
        "dupes_extras": dupes_e,
        "refs_huerfanas": refs_faltan[:20],
        "sha256": sha256(cat_path),
        "bytes": os.path.getsize(cat_path),
    }
    if dupes_s or dupes_t or dupes_e or refs_faltan:
        report["estado"] = "ERROR"
        report["errores"].append(f"Catálogo v3: dupes={dupes_s + dupes_t + dupes_e} refs_huerfanas={refs_faltan[:10]}")

    # 3) Legados históricos
    leg = {}
    leg_dir = os.path.join(ROOT, "data", "backup", "legados")
    if os.path.isdir(leg_dir):
        for fn in sorted(os.listdir(leg_dir)):
            if not fn.endswith(".json"):
                continue
            p = os.path.join(leg_dir, fn)
            try:
                d = json.load(open(p, encoding="utf-8"))
                leg[fn] = {"entidades": count_entities(d), "bytes": os.path.getsize(p), "sha256": sha256(p), "valido": True}
            except Exception as e:
                leg[fn] = {"valido": False, "error": str(e)}
                report["estado"] = "ERROR"
                report["errores"].append(f"legados/{fn}: {e}")
    report["detalle"]["legados"] = leg

    # 4) Snapshot del día data/backup/2026-12-31 (byte-idéntico a legados/catálogo)
    snap_dir = os.path.join(ROOT, "data", "backup", "2026-12-31")
    snap = {}
    if os.path.isdir(snap_dir):
        for fn in sorted(os.listdir(snap_dir)):
            if not fn.endswith(".json"):
                continue
            p = os.path.join(snap_dir, fn)
            snap[fn] = {"bytes": os.path.getsize(p), "sha256": sha256(p), "valido": True}
            try:
                json.load(open(p, encoding="utf-8"))
            except Exception as e:
                snap[fn]["valido"] = False
                report["estado"] = "ERROR"
                report["errores"].append(f"snapshot/{fn}: {e}")
    report["detalle"]["snapshot_dia"] = snap
    # comparación contra legados (los catálogos se comparan contra assets/catalog.json)
    mismas = 0
    divergentes = []
    for fn, info in snap.items():
        if fn in ("catalog.json", "catalog-worker.json"):
            if sha256(cat_path) == info["sha256"]:
                mismas += 1
            else:
                divergentes.append(fn)
            continue
        src = os.path.join(leg_dir, fn)
        if os.path.exists(src) and sha256(src) == info["sha256"]:
            mismas += 1
        else:
            divergentes.append(fn)
    report["detalle"]["snapshot_dia"]["comparacion"] = {"idénticos": mismas, "divergentes": divergentes}
    if divergentes:
        report["errores"].append(f"Snapshot del día diverge de legados: {divergentes}")
    if "manifest.json" not in snap:
        report["avisos"].append("data/backup/2026-12-31/ no trae manifest.json (9 JSON sin manifiesto; no bloquean el respaldo)")

    # 5) Copias del catálogo en todo el repo (SHA-256 vs assets/catalog.json)
    cat_sha = sha256(cat_path)
    copias = []
    for p in walk_json():
        if p == cat_path:
            continue
        if os.path.basename(p) in ("catalog.json", "catalog-worker.json"):
            copias.append((os.path.relpath(p, ROOT), sha256(p)))
    mismas_copias = sum(1 for _, h in copias if h == cat_sha)
    report["detalle"]["copias_catalogo"] = {"total": len(copias), "idénticas": mismas_copias, "divergentes": [r for r, h in copias if h != cat_sha]}
    if len(copias) != mismas_copias:
        report["aviso"] = f"Hay {len(copias) - mismas_copias} copias de catálogo divergentes"

    # 6) Archivos críticos existentes
    crit = {
        "assets/catalog.json": cat_path,
        "data/backup/legados/suites.json": os.path.join(leg_dir, "suites.json"),
        "data/backup/legados/tools.json": os.path.join(leg_dir, "tools.json"),
        "data/backup/legados/tools_extras.json": os.path.join(leg_dir, "tools_extras.json"),
        "data/backup/legados/servicios.json": os.path.join(leg_dir, "servicios.json"),
        "data/backup/legados/extras.json": os.path.join(leg_dir, "extras.json"),
        "data/backup/legados/insumos.json": os.path.join(leg_dir, "insumos.json"),
        "data/backup/legados/reglas-cobro.json": os.path.join(leg_dir, "reglas-cobro.json"),
    }
    faltan = [k for k, v in crit.items() if not os.path.exists(v)]
    report["detalle"]["criticos"] = {"esperados": len(crit), "presentes": len(crit) - len(faltan), "faltantes": faltan}
    if faltan:
        report["estado"] = "ERROR"
        report["errores"].append(f"Faltan archivos críticos: {faltan}")

    report["fecha_utc"] = __import__("datetime").datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["estado"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
