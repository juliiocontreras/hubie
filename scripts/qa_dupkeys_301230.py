#!/usr/bin/env python3
"""Detecta claves duplicadas en todos los JSON del repo (excluye node_modules/.git)."""
import json
import os

ROOT = r"C:/Users/julii/hubie"
EXCLUDE = {".git", "node_modules", "__pycache__", ".pytest_cache", ".slim"}


class Dup(dict):
    def __init__(self, pairs):
        super().__init__()
        self.dups = []
        for k, v in pairs:
            if k in self:
                self.dups.append(k)
            self[k] = v


def main():
    total = dup_files = 0
    examples = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE]
        for fn in filenames:
            if not fn.endswith(".json"):
                continue
            total += 1
            p = os.path.join(dirpath, fn)
            try:
                with open(p, encoding="utf-8-sig") as f:
                    doc = json.load(f, object_pairs_hook=Dup)
            except Exception as e:
                print("INVALIDO:", os.path.relpath(p, ROOT), e)
                continue
            dups = getattr(doc, "dups", [])
            if dups:
                dup_files += 1
                examples.append((os.path.relpath(p, ROOT), dups[:5]))
    print(f"json={total} con_claves_duplicadas={dup_files}")
    for p, d in examples[:20]:
        print("  ", p, d)


if __name__ == "__main__":
    main()