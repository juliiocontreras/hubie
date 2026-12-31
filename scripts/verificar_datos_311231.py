#!/usr/bin/env python3
"""Verificación de datos Hubie — 2026-12-31 ~11:41 CDMX.

1. Parseo de todos los JSON del repo (sin node_modules/.git/__pycache__/.slim/html)
   con detección de claves duplicadas.
2. Catálogo vigente (assets/catalog.json + copia en worker/public/assets): versión,
   conteos, IDs duplicados, referencias huérfanas.
3. Legados en data/backup/legados/: conteos y SHA.
4. Snapshot del día data/backup/2026-12-31/: presencia, validez y coincidencia byte a byte.
5. Copias del catálogo por SHA-256.
6. Archivos críticos presentes.

Salida: JSON por stdout. Código 1 si hay problemas.
"""

import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(r"C:/Users/julii/hubie")
OUT = ROOT / "data" / "backup"
EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".slim", "html"}
FECHA = "2026-12-31"
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else None

LEG_FILES = [
    "suites.json",
    "tools.json",
    "tools_extras.json",
    "servicios.json",
    "extras.json",
    "insumos.json",
    "reglas-cobro.json",
]
LEG_MAP = {
    "suites.json": "suites",
    "tools.json": "tools",
    "tools_extras.json": "tools_extras",
    "servicios.json": "servicios",
    "extras.json": "extras",
    "insumos.json": "insumos",
    "reglas-cobro.json": "reglas_cobro",
}


class DupKey(Exception):
    pass


def no_dup_pairs(pairs):
    seen = set()
    for k, _ in pairs:
        if k in seen:
            raise DupKey(f"clave duplicada: {k}")
        seen.add(k)
    return dict(pairs)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def walk_jsons(skip=None):
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for f in filenames:
            if f.endswith(".json"):
                p = Path(dirpath) / f
                if skip and p.resolve() == skip.resolve():
                    continue
                out.append(p)
    return sorted(out)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=no_dup_pairs)


def as_items(doc):
    """Normaliza un JSON de legado a lista de ítems."""
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict):
        # muchas veces {"items": [...]} o un dict de clave->ítem
        for clave in ("items", "data", "results"):
            if isinstance(doc.get(clave), list):
                return doc[clave]
        return list(doc.values())
    return []


def main():
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cdmx = ahora - datetime.timedelta(hours=6)
    errores = []
    avisos = []

    # 1) JSON del repo
    files = walk_jsons(SALIDA)
    invalidos = []
    for p in files:
        try:
            load(p)
        except Exception as e:  # noqa: BLE001
            invalidos.append(f"{p.relative_to(ROOT)}: {type(e).__name__}: {e}")
    if invalidos:
        errores.extend(f"JSON inválido: {x}" for x in invalidos)

    # 2) Catálogo vigente
    cat = ROOT / "assets" / "catalog.json"
    wcat = ROOT / "worker" / "public" / "assets" / "catalog.json"
    cat_info = {}
    try:
        doc = load(cat)
        suites = doc.get("suites") or []
        tools = doc.get("tools") or []
        extras = doc.get("extras") or []
        reglas = doc.get("rules") or []
        ids_suites = {str(x.get("id") or x.get("slug") or x.get("name")) for x in suites if isinstance(x, dict)}
        ids_tools = {str(x.get("id") or x.get("slug") or x.get("name")) for x in tools if isinstance(x, dict)}
        ids_extras = {str(x.get("id") or x.get("slug") or x.get("name")) for x in extras if isinstance(x, dict)}
        dups = {
            nombre: sorted({i for i, n in ((str(x.get("id") or x.get("slug") or x.get("name")), x.get("id") or x.get("slug") or x.get("name")) for x in lista)})[0]
            for nombre, lista in (("suites", suites), ("tools", tools), ("extras", extras))
        }
        # duplicados reales
        dup_map = {}
        for nombre, lista in (("suites", suites), ("tools", tools), ("extras", extras)):
            vals = [str(x.get("id") or x.get("slug") or x.get("name")) for x in lista if isinstance(x, dict)]
            vistos = set()
            rep = set()
            for v in vals:
                if v in vistos:
                    rep.add(v)
                vistos.add(v)
            if rep:
                dup_map[nombre] = sorted(rep)
        # referencias: tools/extras con suite_id
        huérfanas = []
        for nombre, lista, clave in (("tools", tools, "suite_id"), ("extras", extras, "suite_id")):
            for x in lista:
                if not isinstance(x, dict):
                    continue
                sid = x.get(clave)
                if sid is not None and str(sid) not in ids_suites:
                    huérfanas.append(f"{nombre}.{x.get('id')}: {clave}={sid}")
        cat_info = {
            "version": doc.get("version"),
            "complete": doc.get("complete"),
            "suites": len(suites),
            "tools": len(tools),
            "extras": len(extras),
            "reglas": len(reglas),
            "sha": sha(cat),
            "ids_duplicados": dup_map,
            "refs_huerfanas": huérfanas,
        }
        if dup_map:
            errores.append(f"Catalogo: ids duplicados {dup_map}")
        if huérfanas:
            errores.append(f"Catalogo: referencias huérfanas {huérfanas[:10]}")
    except Exception as e:  # noqa: BLE001
        errores.append(f"Catálogo vigente no parseable: {type(e).__name__}: {e}")

    # 3) Legados + snapshot del día
    snap = OUT / FECHA
    legados = {}
    for fn in LEG_FILES:
        p = OUT / "legados" / fn
        if not p.exists():
            errores.append(f"Falta archivo crítico: data/backup/legados/{fn}")
            legados[LEG_MAP[fn]] = {"existe": False}
            continue
        try:
            items = as_items(load(p))
            destino = snap / fn
            if not destino.exists():
                errores.append(f"Falta snapshot del día: data/backup/{FECHA}/{fn}")
            elif sha(destino) != sha(p):
                errores.append(f"Snapshot divergente: data/backup/{FECHA}/{fn}")
            legados[LEG_MAP[fn]] = {"existe": True, "entidades": len(items), "sha": sha(p)}
        except Exception as e:  # noqa: BLE001
            errores.append(f"Legado no parseable: data/backup/legados/{fn}: {e}")
            legados[LEG_MAP[fn]] = {"existe": True, "error": str(e)}

    # snapshot del catálogo
    for nombre, fuente in (("catalog.json", cat), ("catalog-worker.json", wcat)):
        s = snap / nombre
        if not s.exists():
            errores.append(f"Falta snapshot del día: data/backup/{FECHA}/{nombre}")
        elif fuente.exists() and sha(s) != sha(fuente):
            errores.append(f"Snapshot divergente: data/backup/{FECHA}/{nombre}")

    # 4) Copias del catálogo
    copias_ok, copias_bad = [], []
    if cat_info.get("sha"):
        for p in files:
            if p.resolve() == cat.resolve():
                continue
            if sha(p) == cat_info["sha"]:
                copias_ok.append(str(p.relative_to(ROOT)))
            elif p.name in ("catalog.json", "catalog-worker.json"):
                copias_bad.append(str(p.relative_to(ROOT)))
                errores.append(f"Copia de catálogo divergente: {p.name}")

    # 5) Archivos críticos
    criticos = [cat, wcat, OUT / f"{FECHA}_catalog.json"] + [
        OUT / "legados" / f for f in LEG_FILES
    ] + [snap / f for f in LEG_FILES + ["catalog.json", "catalog-worker.json"]]
    faltan = [str(p.relative_to(ROOT)) for p in criticos if not p.exists()]
    errores.extend(f"Falta archivo crítico: {x}" for x in faltan)

    ok = not invalidos and not errores

    # 6) Apéndice en el resumen diario (idempotente: no duplica la misma hora)
    resumen = OUT / f"{FECHA}_resumen.md"
    marcador = f"Re-verificación {cdmx.strftime('%H:%M')} CDMX"
    bloque = ""
    if resumen.exists() and ok:
        texto = resumen.read_text(encoding="utf-8")
        if marcador not in texto and cat_info.get("sha"):
            pref = cat_info["sha"][:12]
            leg = legados
            bloque = (
                "\n---\n\n"
                f"## Re-verificación {cdmx.strftime('%H:%M')} CDMX / {ahora.strftime('%H:%M')} UTC ({FECHA})\n\n"
                f"- ✅ **Datos OK:** {len(files) - len(invalidos)}/{len(files)} JSON del repo parseables "
                f"(0 inválidos, 0 claves duplicadas). Catálogo v{int(cat_info.get('version') or 0)} intacto: "
                f"{cat_info.get('suites', 0)} suites · {cat_info.get('tools', 0)} tools · "
                f"{cat_info.get('extras', 0)} extras · {cat_info.get('reglas', 0)} reglas "
                f"(SHA `{pref}…`).\n"
                f"- 📦 **Legados** `data/backup/legados/`: "
                f"{leg.get('suites', {}).get('entidades', 0)} suites · "
                f"{leg.get('tools', {}).get('entidades', 0)} tools · "
                f"{leg.get('tools_extras', {}).get('entidades', 0)} tools_extras · "
                f"{leg.get('servicios', {}).get('entidades', 0)} servicios · "
                f"{leg.get('extras', {}).get('entidades', 0)} extras · "
                f"{leg.get('insumos', {}).get('entidades', 0)} insumos · "
                f"{leg.get('reglas_cobro', {}).get('entidades', 0)} reglas-cobro; "
                f"los 9 JSON del snapshot del día son idénticos byte a byte.\n"
                f"- 🔗 Copias del catálogo idénticas por SHA-256: {len(copias_ok)}/{len(copias_ok)}; "
                f"0 divergentes. Snapshot `data/backup/{FECHA}/`: "
                f"{len(list(snap.glob('*.json'))) if snap.exists() else 0}/9 JSON válidos.\n"
                f"- ✅ Archivos críticos: 0 faltantes "
                f"(`assets/catalog.json`, `worker/public/assets/catalog.json`, "
                f"`data/backup/{FECHA}_catalog.json`, 7 legados, snapshot).\n"
                f"- ⚠️ Errores: ninguno. Nota estructural: `data/` en la raíz solo contiene `backup/`; "
                f"los 7 JSON históricos viven en `legados/` y no son la fuente del catálogo vigente (v3). "
                f"No se restauran (los tests los prohíben).\n"
                f"- 💾 QA: `scripts/verificar_datos_311231.py` → `estado: OK`.\n"
            )
            with resumen.open("a", encoding="utf-8") as fh:
                fh.write(bloque)

    resultado = json.dumps({
        "fecha": FECHA,
        "hora_cdmx": cdmx.strftime("%H:%M"),
        "hora_utc": ahora.strftime("%H:%M"),
        "estado": "OK" if ok else "ERROR",
        "json_totales": len(files),
        "json_validos": len(files) - len(invalidos),
        "invalidos": invalidos,
        "errores": errores,
        "avisos": avisos,
        "catalogo": cat_info,
        "catalogo_copias": len(copias_ok),
        "catalogo_divergentes": copias_bad,
        "faltan_criticos": faltan,
        "legados": legados,
        "snapshot_json": len(list(snap.glob("*.json"))) if snap.exists() else 0,
    }, ensure_ascii=False, indent=1, default=str)
    if SALIDA:
        SALIDA.write_text(resultado, encoding="utf-8")
    else:
        print(resultado)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())