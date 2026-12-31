#!/usr/bin/env python3
"""PPA barrida 29/12/2026 21:15 — auditoría estática de Hubie Madre."""
import json
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = {}


def rel(p):
    return str(Path(p).relative_to(ROOT))


def walk_exts(exts, skip=()):
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git", "data/backup", "docs"}]
        for fn in filenames:
            if fn.endswith(exts):
                yield Path(dirpath) / fn


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.images = []
        self.controls = 0
        self.controls_named = 0
        self.unclosed = []
        self._stack = []
        self._void = {"area", "base", "br", "col", "embed", "hr", "img", "input",
                      "link", "meta", "param", "source", "track", "wbr"}

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.append(d["id"])
        if tag == "img":
            self.images.append(d.get("alt"))
        if tag in ("input", "select", "textarea", "button", "a"):
            self.controls += 1
            if d.get("aria-label") or d.get("title") or d.get("alt") or d.get("value") or d.get("type") == "submit":
                self.controls_named += 1
        if tag not in self._void:
            self._stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in self._void:
            return
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        elif tag in self._stack:
            while self._stack and self._stack[-1] != tag:
                self._stack.pop()
            if self._stack:
                self._stack.pop()
        else:
            self.unclosed.append(tag)


def css_unused_vars(css_text, all_css):
    declared = set(re.findall(r"(--[A-Za-z0-9_-]+)\s*:", css_text))
    used = set(re.findall(r"var\((--[A-Za-z0-9_-]+)", all_css))
    return sorted(declared - used)


def js_func_names(src):
    return re.findall(r"(?:function\s+([A-Za-z_$][\w$]*)|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function|\([^)]*\)\s*=>|\w+\s*=>))", src)


def main():
    html_files = sorted(walk_exts(".html"))
    js_files = sorted(walk_exts(".js"))
    css_files = sorted(walk_exts(".css"))
    json_files = [p for p in walk_exts(".json")]

    total_bytes = sum(p.stat().st_size for p in html_files + js_files + css_files)
    total_lines = sum(sum(1 for _ in p.open(encoding="utf-8", errors="ignore")) for p in html_files + js_files + css_files)

    img_no_alt = 0
    unclosed_tags = {}
    file_ids = {}
    for p in html_files:
        c = Checker()
        c.feed(p.read_text(encoding="utf-8", errors="ignore"))
        file_ids.setdefault(rel(p), []).extend(c.ids)
        img_no_alt += sum(1 for a in c.images if not a)
        if c.unclosed:
            unclosed_tags[rel(p)] = c.unclosed[:5]

    # botones/anclas sin texto accesible ni atributo de nombre
    unnamed = []
    for p in html_files:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"<(button|a)\b([^>]*)>(.*?)</\1>", txt, re.S | re.I):
            attrs, body = m.group(2), m.group(3)
            name = re.sub(r"<[^>]+>", " ", body)
            name = re.sub(r"\s+", " ", name).strip()
            if not name and "aria-label" not in attrs and "title" not in attrs and "alt" not in attrs:
                unnamed.append((rel(p), m.group(1), m.group(2)[:220]))

    css_blob = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in css_files)
    all_text = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in html_files + js_files + css_files
    )
    root_vars = set(re.findall(r"(--[A-Za-z0-9_-]+)\s*:", css_blob))
    used_vars = set(re.findall(r"var\((--[A-Za-z0-9_-]+)", all_text))
    unused_css_vars = sorted(root_vars - used_vars)

    # funciones repetidas en admin-console.js (alcance del panel Madre)
    adm = ROOT / "assets/admin-console.js"
    adm_src = adm.read_text(encoding="utf-8", errors="ignore") if adm.exists() else ""
    names = [n for pair in js_func_names(adm_src) for n in pair if n]
    from collections import Counter
    dup_funcs = {n: c for n, c in Counter(names).items() if c > 1}

    # JSON
    bad_json = []
    for p in json_files:
        try:
            json.loads(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception as e:
            bad_json.append(f"{rel(p)}: {e}")

    OUT["files"] = {
        "html": len(html_files), "js": len(js_files), "css": len(css_files), "json": len(json_files),
        "bytes": total_bytes, "lines": total_lines,
    }
    dup_ids = {f: {i: c for i, c in Counter(ids).items() if c > 1}
               for f, ids in file_ids.items()}
    dup_ids = {f: d for f, d in dup_ids.items() if d}
    OUT["html_ids"] = {"duplicados": dup_ids,
                      "total_ids": sum(len(v) for v in file_ids.values())}
    OUT["a11y"] = {"img_sin_alt": img_no_alt, "controles_sin_nombre_texto": unnamed[:10],
                  "tags_sin_cerrar": unclosed_tags, "html_con_ids_dup": len(dup_ids)}
    OUT["css"] = {"archivos": len(css_files), "variables_no_usadas": unused_css_vars[:20],
                "total_variables": len(root_vars)}
    OUT["js"] = {"admin_console_lines": len(adm_src.splitlines()),
              "funciones_nombradas": len(names), "nombres_repetidos": dict(list(sorted(dup_funcs.items(), key=lambda x: -x[1]))[:15])}
    OUT["json"] = {"total": len(json_files), "invalidos": bad_json[:10]}

    print(json.dumps(OUT, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()