#!/usr/bin/env python3
"""QA de salud del repo hubie (solo lectura, sin modificaciones)."""
import json, os, sys, subprocess

ROOT = "C:/Users/julii/hubie"
os.chdir(ROOT)

def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return r.stdout.strip(), r.returncode

def main():
    report = []
    report.append("== RUTAS CLAVE ==")
    keys = ["madre/index.html", "template/index.html", "data/suites.json", "webapp/", "turso/migrations/", "server.mjs"]
    for k in keys:
        exists = os.path.exists(k)
        report.append(f"{'OK ' if exists else 'FALTA'} {k}")

    report.append("\n== JSON EN data/ (incluye subcarpetas) ==")
    jsons = []
    for dirpath, dirnames, filenames in os.walk("data"):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules")]
        for fn in filenames:
            if fn.endswith(".json"):
                jsons.append(os.path.join(dirpath, fn))
    # también JSON en la raíz
    for fn in sorted(os.listdir(".")):
        if fn.endswith(".json"):
            jsons.append(fn)
    jsons = sorted(set(jsons))
    bad, ok = [], 0
    for f in jsons:
        try:
            with open(f, encoding="utf-8") as fh:
                json.load(fh)
            ok += 1
        except Exception as e:
            bad.append((f, str(e)))
    report.append(f"total={len(jsons)} validos={ok} invalidos={len(bad)}")
    for f, e in bad:
        report.append(f"  INVALIDO {f} -> {e}")

    report.append("\n== CATÁLOGO suites.json (si existe) ==")
    cand = [p for p in jsons if p.endswith("suites.json")]
    if not cand:
        report.append("No se encontró ningún suites.json")
    for f in cand:
        try:
            d = json.load(open(f, encoding="utf-8"))
            n = len(d) if isinstance(d, list) else len(d.get("suites", d)) if isinstance(d, dict) else "?"
            report.append(f"{f}: tipo={type(d).__name__} entradas={n}")
        except Exception as e:
            report.append(f"{f}: ERROR {e}")

    report.append("\n== TURROS / MIGRACIONES ==")
    mig_dir = "turso/migrations"
    if os.path.isdir(mig_dir):
        migs = sorted(f for f in os.listdir(mig_dir) if f.endswith(".sql"))
        report.append(f"turso/migrations: {len(migs)} archivos .sql")
        report.append("  últimos: " + ", ".join(migs[-5:]))
    else:
        report.append("turso/migrations AUSENTE")

    report.append("\n== EQUIVALENTES ACTUALES ==")
    for k in ["app/index.html", "assets/catalog.json", "worker/public", "server.mjs"]:
        report.append(f"{'OK ' if os.path.exists(k) else 'FALTA'} {k}")

    report.append("\n== NOTA ==")
    report.append("madre/index.html, template/index.html, data/suites.json y webapp/ fueron")
    report.append("eliminados deliberadamente (cleanup de código muerto; tests/deadcode-cleanup.test.mjs")
    report.append("los prohíbe). Su equivalente actual es app/ + worker/public + turso/migrations.")

    report.append("\n== WEBAPP (Next.js / Supabase) ==")
    if os.path.isdir("webapp"):
        out, rc = sh("ls webapp")
        report.append("webapp existe: " + out[:300])
        out2, _ = sh("grep -ril 'supabase' webapp --include=*.ts --include=*.tsx --include=*.js --include=*.sql --include=*.json 2>/dev/null | head -5")
        report.append("referencias supabase en webapp: " + (out2 or "ninguna"))
    else:
        report.append("webapp/ AUSENTE en el repo")
        out, _ = sh("grep -ril 'supabase' --include=*.sql --include=*.ts --include=*.tsx --include=*.js . 2>/dev/null | grep -v node_modules | head -8")
        report.append("archivos con 'supabase' fuera de webapp: " + (out or "ninguno"))

    report.append("\n== GIT ==")
    def git(*args):
        r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)
        return r.stdout.strip()

    report.append("HEAD: " + (git("log", "-1", "--date=iso", "--format=%h %ad %s") or "(sin commits)"))
    report.append("archivos sin rastrear/modificar: " + str(len(git("status", "--porcelain").splitlines())))
    report.append("últimos commits:\n" + git("log", "--oneline", "-5"))

    report.append("\n== JSON REPO (excluye node_modules/.git) ==")
    bad2, ok2, total2 = [], 0, 0
    for dp, dn, fn in os.walk("."):
        dn[:] = [d for d in dn if d not in (".git", "node_modules", "__pycache__", ".pytest_cache", ".slim")]
        for f in fn:
            if f.endswith(".json"):
                total2 += 1
                p = os.path.join(dp, f)
                try:
                    json.load(open(p, encoding="utf-8")); ok2 += 1
                except Exception as e:
                    bad2.append((p, str(e)))
    report.append(f"total={total2} validos={ok2} invalidos={len(bad2)}")
    for f, e in bad2[:20]:
        report.append(f"  INVALIDO {f} -> {e}")

    print("\n".join(report))

if __name__ == "__main__":
    main()
