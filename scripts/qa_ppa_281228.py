#!/usr/bin/env python3
"""PPA v2.0 — barrida 28/12/2026: inventario, duplicados, CSS muerto y datos.

Salida: data/backup/qa_ppa_281228.json + resumen por consola.
Solo lectura: no modifica código de producción.
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE_DIRS = {"node_modules", ".git", "__pycache__"}
EXCLUDE_FILES = {"package-lock.json"}


def walk(exts):
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            if fn in EXCLUDE_FILES:
                continue
            if any(fn.endswith(e) for e in exts):
                yield os.path.join(dirpath, fn)


def size_lines(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    return len(raw), raw.count(b"\n") + (0 if raw.endswith(b"\n") or not raw else 1)


def inventory():
    items = []
    for path in walk((".html", ".js", ".mjs", ".css", ".json", ".py")):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        if rel.startswith("presentaciones/") or rel.startswith("data/backup/"):
            continue
        if "/assets/" in rel and rel.endswith((".png", ".webp", ".svg", ".ico")):
            continue
        size, lines = size_lines(path)
        mtime = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")
        items.append({"path": rel, "bytes": size, "lines": lines, "mtime": mtime})
    items.sort(key=lambda x: (-x["bytes"], x["path"]))
    return items


FUNC_RE = re.compile(r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\(")
CONST_FUNC_RE = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\s*\([^)]*\)\s*=>|\([^)]*\)\s*=>|\w+\s*=>)")


def js_functions(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    names = FUNC_RE.findall(text) + CONST_FUNC_RE.findall(text)
    return names


def _extract_balanced(text, start):
    """Extrae el bloque {...} que empieza en start (índice de '{'), ignorando strings/comentarios."""
    i = start
    depth = 0
    quote = None
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "/" and i + 1 < len(text) and text[i + 1] == "/":
            nl = text.find("\n", i)
            i = len(text) if nl == -1 else nl
            continue
        elif ch == "/" and i + 1 < len(text) and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = len(text) if end == -1 else end + 2
            continue
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    return None


def _normalize(block):
    return " ".join(block.split())


def duplicate_function_bodies():
    """Funciones con cuerpo idéntico en archivos distintos (duplicación real)."""
    bodies = defaultdict(list)
    for path in walk((".js", ".mjs")):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        text = open(path, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r"\bfunction\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{", text):
            name = m.group(1)
            block = _extract_balanced(text, m.end() - 1)
            if block:
                bodies[_normalize(block)].append((rel, name))
        for m in re.finditer(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\s*\([^)]*\)\s*)?\{", text):
            name = m.group(1)
            block = _extract_balanced(text, m.end() - 1)
            if block:
                bodies[_normalize(block)].append((rel, name))
    out = {}
    for body, items in bodies.items():
        files = sorted({p for p, _ in items})
        if len(files) > 1:
            out[body[:80]] = {"files": files, "nombres": sorted({n for _, n in items})[:6]}
    return out


def duplicate_functions():
    seen = defaultdict(list)
    for path in walk((".js", ".mjs")):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        for name in js_functions(path):
            seen[name].append(rel)
    dup = {name: sorted(set(paths)) for name, paths in seen.items() if len(set(paths)) > 1}
    return dup


CSS_BLOCK_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
SELECTOR_SPLIT_RE = re.compile(r",(?![^()]*\))")


def css_selectors(css):
    out = []
    for sel, body in CSS_BLOCK_RE.findall(css):
        sel = sel.strip()
        if not sel or sel.startswith("@"):
            continue
        for part in SELECTOR_SPLIT_RE.split(sel):
            part = part.strip()
            if part and not part.startswith("@"):
                out.append(part)
    return out


def css_unused():
    css_files = list(walk((".css",)))
    css_text = {}
    for path in css_files:
        css_text[os.path.relpath(path, ROOT)] = open(path, encoding="utf-8", errors="ignore").read()
    usage = {}
    for path in walk((".html", ".js", ".mjs")):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        usage[rel] = open(path, encoding="utf-8", errors="ignore").read()

    def used(selector):
        # comparación simple: último bloque del selector (p. ej. .btn-primary -> btn-primary)
        token = selector.split()[-1].strip(".#:[fan '\"")
        token = token.lstrip(".#")
        if not token or len(token) < 2:
            return True
        if token in usage_any:
            return True
        return any(token in text for text in usage.values())

    usage_any = " ".join(usage.keys())
    unused = []
    for rel, css in css_text.items():
        for sel in css_selectors(css):
            base = sel.split("::")[0].split(";")[0].strip()
            if not base or base.startswith("@media") or base.startswith("@supports"):
                continue
            if not used(base):
                unused.append({"file": rel, "selector": base[:120]})
    return unused[:200], len(unused)


def css_variables():
    defined = set()
    used = set()
    for path in walk((".css",)):
        text = open(path, encoding="utf-8", errors="ignore").read()
        defined.update(re.findall(r"--([A-Za-z0-9_-]+)\s*:", text))
        used.update(re.findall(r"var\(--([A-Za-z0-9_-]+)", text))
    return sorted(defined - used)


def duplicate_rules():
    groups = defaultdict(list)
    for path in walk((".css",)):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        css = open(path, encoding="utf-8", errors="ignore").read()
        for sel, body in CSS_BLOCK_RE.findall(css):
            body = " ".join(body.split())
            if len(body) < 20:
                continue
            key = (sel.strip()[:160], body[:400])
            groups[key].append(rel)
    return {f"{k[0]} || {k[1]}": sorted(set(v)) for k, v in groups.items() if len(set(v)) > 1}


def html_checks():
    duplicate_ids = {}
    missing_alt = []
    unnamed_buttons = []
    for path in walk((".html",)):
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        text = open(path, encoding="utf-8", errors="ignore").read()
        ids = Counter(re.findall(r"\bid=[\"']([^\"']+)[\"']", text))
        dup = {k: v for k, v in ids.items() if v > 1}
        if dup:
            duplicate_ids[rel] = dup
        for m in re.finditer(r"<img\b[^>]*>", text, re.I):
            tag = m.group(0)
            if 'alt=' not in tag.lower():
                missing_alt.append((rel, tag[:120]))
        for m in re.finditer(r"<button\b[^>]*>.*?</button>", text, re.S | re.I):
            tag = m.group(0)
            if not re.search(r"aria-label=|>\s*[^<\s]", tag, re.I):
                unnamed_buttons.append((rel, tag[:120]))
    return {
        "html_files": len(list(walk((".html",)))),
        "duplicate_ids": duplicate_ids,
        "imgs_without_alt": len(missing_alt),
        "buttons_without_name": len(unnamed_buttons),
        "examples": {"missing_alt": missing_alt[:10], "buttons": unnamed_buttons[:10]},
    }


def data_checks():
    out = {"catalog": {}, "legacy": {}, "problemas": []}
    cat_path = os.path.join(ROOT, "worker/public/assets/catalog.json")
    if os.path.exists(cat_path):
        d = json.load(open(cat_path, encoding="utf-8-sig"))
        suites = d.get("suites") or []
        tools = d.get("tools") or []
        ids = {t.get("id") for t in tools}
        missing = [(s.get("id"), t) for s in suites for t in (s.get("tools") or []) if t not in ids]
        out["catalog"] = {
            "version": d.get("version"),
            "complete": d.get("complete"),
            "suites": len(suites),
            "tools": len(tools),
            "extras": len(d.get("extras") or []),
            "refs_sin_tool": missing[:20],
            "total_refs_faltantes": len(missing),
        }
        if missing:
            out["problemas"].append(f"catálogo: {len(missing)} referencias a tools inexistentes")

    day = os.path.join(ROOT, "data/backup/2026-12-27")
    if os.path.isdir(day):
        def load(name):
            return json.load(open(os.path.join(day, name), encoding="utf-8-sig"))
        suites = load("suites.json")
        tools = load("tools.json")
        extras = load("tools_extras.json")
        tool_ids = {t.get("id") for t in tools} | {t.get("id") for t in extras}
        orfanes = [(s.get("id"), t) for s in suites for t in (s.get("tools") or []) if t not in tool_ids]
        out["legacy"] = {
            "suites": len(suites),
            "tools": len(tools),
            "tools_extras": len(extras),
            "refs_orphan": orfanes[:20],
            "total_orphan": len(orfanes),
        }
        if orfanes:
            out["problemas"].append(f"legados: {len(orfanes)} referencias huérfanas")
    return out


def main():
    inv = inventory()
    total_bytes = sum(i["bytes"] for i in inv)
    total_lines = sum(i["lines"] for i in inv)
    dup_funcs = duplicate_function_bodies()
    unused_css, unused_total = css_unused()
    unused_vars = css_variables()
    dup_rules = duplicate_rules()
    html = html_checks()
    data = data_checks()
    report = {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "proyecto": "Hubie SaaS",
        "inventario": {"archivos": len(inv), "bytes": total_bytes, "lineas": total_lines,
                      "top10": inv[:10]},
        "duplicados": {
            "funciones_js_repetidas": len(dup_funcs),
            "detalle": dict(list(dup_funcs.items())[:30]),
        },
        "css": {
            "selectores_posiblemente_no_usados": unused_total,
            "muestras": unused_css[:40],
            "variables_no_usadas": unused_vars[:40],
            "total_variables_no_usadas": len(unused_vars),
            "reglas_duplicadas": len(dup_rules),
            "reglas_muestra": list(dup_rules.items())[:10],
        },
        "html": html,
        "datos": data,
    }
    out = os.path.join(ROOT, "data/backup/qa_ppa_281228.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    print(json.dumps({
        "archivos_codigo": len(inv),
        "bytes": total_bytes,
        "lineas": total_lines,
        "funciones_duplicadas": len(dup_funcs),
        "selectores_css_sospechosos": unused_total,
        "variables_css_no_usadas": len(unused_vars),
        "reglas_css_duplicadas": len(dup_rules),
        "html": {"duplicate_ids": html["duplicate_ids"], "imgs_without_alt": html["imgs_without_alt"],
                 "buttons_without_name": html["buttons_without_name"]},
        "datos_problemas": data["problemas"],
        "salida": os.path.relpath(out, ROOT),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()