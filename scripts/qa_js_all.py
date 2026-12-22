#!/usr/bin/env python3
"""QA: sintaxis de todos los JS del repo (assets, worker/public/assets, platform, scripts)."""
import os, subprocess, sys, tempfile

ROOT = "C:/Users/julii/hubie"
SKIP_DIRS = {".git", "node_modules", ".pytest_cache", "__pycache__", "presentaciones"}

def js_files():
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if fn.endswith(".js"):
                out.append(os.path.join(base, fn))
    return sorted(out)

def main():
    errores = []
    total = 0
    for p in js_files():
        if p.endswith(".min.js"):
            continue
        total += 1
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        if r.returncode != 0:
            line = (r.stderr or r.stdout).strip().splitlines()
            errores.append({"archivo": os.path.relpath(p, ROOT), "error": " | ".join(line[:3])[:400]})
    print(json.dumps({"total_js": total, "errores": errores}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    import json
    main()