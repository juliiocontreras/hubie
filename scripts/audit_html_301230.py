#!/usr/bin/env python3
"""PPA v2 — chequeo por archivo (ids únicos por documento, nombres accesibles,
label asociado, alt, formularios). Solo producción, excluye presentaciones/."""
import os
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRODUCTION = {"presentaciones"}
EXCLUDE = {"node_modules", ".git", "__pycache__", ".pytest_cache"}


def files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in EXCLUDE]
        for f in fn:
            p = Path(dp) / f
            if p.suffix.lower() == ".html" and str(p.relative_to(ROOT)) not in PRODUCTION:
                yield p


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.img_no_alt = []
        self.no_name = []  # (tag, attrs, texto acumulado)
        self._ctrl = None
        self._buf = []
        self.labels = {}  # for -> texto

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "img" and "alt" not in a:
            self.img_no_alt.append(a.get("src", "?")[:80])
        if tag == "label" and "for" in a:
            self._lbl_for = a["for"]
            self._lbl_txt = []
        if tag in ("a", "button"):
            self._ctrl = tag
            self._buf = []
            self.no_name.append([tag, a, self._buf])
        elif tag in ("input", "select", "textarea") and not a.get("aria-label"):
            self._ctrl = tag
            self._buf = []
            self.no_name.append([tag, a, self._buf])

    def handle_endtag(self, tag):
        if tag == "label" and hasattr(self, "_lbl_for"):
            self.labels[self._lbl_for] = "".join(self._lbl_txt).strip()
            self._lbl_for = None
        if self._ctrl == tag:
            self._ctrl = None

    def handle_data(self, data):
        if self._ctrl:
            self._buf.append(data)
        if hasattr(self, "_lbl_for"):
            self._lbl_txt.append(data)


def main():
    total_files = 0
    dup_total = 0
    img_total = 0
    ctrl_total = 0
    for p in files():
        total_files += 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        dp = P()
        dp.feed(text)
        rel = str(p.relative_to(ROOT))
        dups = sorted({i for i in dp.ids if dp.ids.count(i) > 1})
        if dups:
            dup_total += len(dups)
            print(f"DUP IDS {rel}: {dups}")
        if dp.img_no_alt:
            img_total += len(dp.img_no_alt)
            print(f"IMG SIN ALT {rel}: {dp.img_no_alt[:5]}")
        for tag, a, buf in dp.no_name:
            if tag == "input" and a.get("type") in ("hidden", "submit", "button"):
                continue
            txt = "".join(buf).strip()
            if txt:
                continue
            if a.get("aria-label") or a.get("title") or a.get("alt"):
                continue
            # ¿tiene label for?
            if a.get("id") and a["id"] in dp.labels:
                continue
            ctrl_total += 1
            print(f"CONTROL SIN NOMBRE {rel}: <{tag}> { {k: v for k, v in a.items() if k in ('type','id','name','placeholder')} }")
    print(f"\nRESUMEN: archivos={total_files} ids_dup={dup_total} img_sin_alt={img_total} controles_sin_nombre={ctrl_total}")


if __name__ == "__main__":
    main()
