#!/usr/bin/env python3
"""Health check de Hubie — versión reutilizable.

Delega las comprobaciones del repo en scripts/validate.py (JSON, catálogo
vs respaldo, HTML, JS y drift repo/worker/public) y añade lo que ese no
mira: última actividad en GitHub (rama actual o main), estado de main vs
origin, si la rama actual está publicada y si la API en producción responde.

Uso:  python3 scripts/health_check.py
Salida: resumen por bloque. Código 0 si todo OK, 1 si hay fallo real.
"""
import json
import os
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://hubie-api.juliiocontreras.workers.dev/"
REPO = "juliiocontreras/hubie"

results = []


def check(label, ok, detail=""):
    results.append((label, "OK" if ok else "FAIL", detail))


def sh(args):
    r = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    return r.stdout.strip(), r.stderr.strip(), r.returncode


def http_code(url):
    try:
        r = subprocess.run(
            ["curl", "-s", "-m", "20", "-A", "hubie-health-check/1.0",
             "-o", "/dev/null", "-w", "%{http_code}", url],
            capture_output=True, text=True, timeout=30,
        )
        return r.stdout.strip()
    except Exception:
        return "ERR"


def gh_last(branch):
    """Fecha y mensaje del último commit de una rama en GitHub (vía API)."""
    out, _, _ = sh(["curl", "-s", "-A", "hubie-health-check/1.0",
                    f"https://api.github.com/repos/{REPO}/commits?sha={branch}&per_page=1"])
    try:
        d = json.loads(out)
        return d[0]["commit"]["committer"]["date"][:10], d[0]["commit"]["message"].splitlines()[0][:70]
    except Exception:
        return "", ""


def main():
    # --- GitHub: repo existe y última actividad (rama actual o main) ---
    code = http_code(f"https://api.github.com/repos/{REPO}")
    check(f"Repo GitHub {REPO} (API)", code == "200", f"HTTP {code}")

    sh(["git", "fetch", "origin", "--quiet"])

    branch, _, _ = sh(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    gh_branch = branch if branch != "HEAD" else "main"
    d_main, m_main = gh_last("main")
    d_cur, m_cur = gh_last(gh_branch)
    if d_cur >= d_main:
        gh_date, gh_msg = d_cur, m_cur
    else:
        gh_date, gh_msg = d_main, m_main
    check("Último commit GitHub", bool(gh_date),
          f"{gh_date} — {gh_msg}" if gh_date else "no se pudo consultar")

    # --- Git local ---
    check("Rama actual", bool(branch), branch or "?")

    out, _, _ = sh(["git", "status", "--porcelain"])
    check("Working tree limpio", not out,
          f"{len(out.splitlines())} sin commitear" if out else "limpio")

    # Rama actual publicada en origin (evita perder commits locales).
    upstream, _, _ = sh(["git", "rev-parse", "--verify", "--quiet", f"origin/{branch}"])
    if upstream:
        head_sha, _, _ = sh(["git", "rev-parse", "HEAD"])
        check("Rama publicada en origin", head_sha == upstream,
              "sin commits locales" if head_sha == upstream
              else f"{sh(['git', 'rev-list', '--count', f'origin/{branch}..HEAD'])[0].strip()} local(es) sin empujar")
    else:
        check("Rama publicada en origin", False, f"sin upstream origin/{branch}")

    # Solo main se compara con origin: las ramas de trabajo esperan estar adelante.
    main_ahead, _, _ = sh(["git", "rev-list", "--count", "main..origin/main"])
    main_behind, _, _ = sh(["git", "rev-list", "--count", "origin/main..main"])
    check("main al día con origin",
          main_ahead == "0" and main_behind == "0",
          f"main {main_behind} adelante / {main_ahead} detrás"
          if (main_ahead, main_behind) != ("0", "0") else "sincronizado")

    # --- Repo-level: validate.py (JSON, catálogo, HTML, JS, drift) ---
    v = subprocess.run([sys.executable, "scripts/validate.py"],
                       capture_output=True, text=True, cwd=ROOT, timeout=300)
    tail = "\n".join(v.stdout.strip().splitlines()[-3:])
    check("Validador del repo (validate.py)", v.returncode == 0,
          "todo OK" if v.returncode == 0 else tail[-400:])

    # --- Producción ---
    root_code = http_code(API)
    check("API en producción responde", root_code == "200",
          f"{API} → HTTP {root_code}")

    # --- Arquitectura real: Workers + Turso (no Next.js) ---
    check("Worker + assets desplegables",
          os.path.isfile("worker/src/index.js") and os.path.isdir("worker/public"),
          "worker/src/index.js + worker/public")
    migs = [f for f in os.listdir("turso/migrations") if f.endswith(".sql")] \
        if os.path.isdir("turso/migrations") else []
    check("Schema Turso (migrations)", len(migs) > 0, f"{len(migs)} migraciones .sql")

    # --- Sincronía repo ↔ despliegue ---
    sync_ok = True
    for rel_ in ("madre/app.html", "app/index.html"):
        if os.path.isfile(rel_) and os.path.isfile(f"worker/public/{rel_}"):
            if open(rel_, encoding="utf-8").read() != open(f"worker/public/{rel_}", encoding="utf-8").read():
                sync_ok = False
    check("Repo ↔ worker/public sincronizados", sync_ok,
          "idéntico" if sync_ok else "hay diferencias")

    print("\n=== HUBIE HEALTH CHECK ===")
    print(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print()
    for label, status, detail in results:
        print(f"[{status}] {label}" + (f" — {detail}" if detail else ""))
    fails = sum(1 for _, s, _ in results if s == "FAIL")
    print()
    print(f"RESULTADO: {'TODO OK' if fails == 0 else f'{fails} problema(s)'}")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())