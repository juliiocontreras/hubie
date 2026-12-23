#!/usr/bin/env python3
"""Runner de monitorización: ejecuta todos los QA y escribe un resumen ejecutivo.

Uso: python3 scripts/qa_monitor.py
Salida: data/backup/verificacion_qa.json (sobrescribe el resumen del run).
"""
import json, os, subprocess, sys, datetime

ROOT = "C:/Users/julii/hubie"
REPORT = os.path.join(ROOT, "data", "backup", "verificacion_qa.json")

CHECKS = [
    ("html", "scripts/qa_html_all.py"),
    ("js", "scripts/qa_js_all.py"),
    ("datos", "scripts/qa_datos.py"),
    ("json", "scripts/qa_json.py"),
    ("rutas", "scripts/qa_routes.py"),
    ("a11y", "scripts/qa_a11y.py"),
    ("runtime", "scripts/qa_runtime_smoke.mjs"),
]

def run(script):
    cmd = [sys.executable, script] if script.endswith(".py") else ["node", script]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, timeout=180)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "error": "salida no JSON", "detalle": (r.stdout or r.stderr)[-1500:]}
    if isinstance(data, dict):
        data.setdefault("ok", r.returncode == 0)
    else:
        data = {"ok": r.returncode == 0, "resultado": data}
    return data

def check_live():
    """Comprueba el despliegue real (Worker + Turso)."""
    import urllib.request
    base = "https://hubie-api.juliiocontreras.workers.dev"
    out = {"base": base, "puntos": {}}
    ok = True
    for path in ("/healthz", "/madre/app.html", "/app/"):
        try:
            req = urllib.request.Request(base + path, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
            })
            with urllib.request.urlopen(req, timeout=15) as r:
                item = {"http": r.status}
                if path == "/healthz":
                    body = r.read(4000).decode("utf-8", "replace")
                    try:
                        j = json.loads(body)
                        item["database"] = j.get("database")
                        item["readyForLive"] = j.get("setup", {}).get("readyForLive")
                        if j.get("status") != "ok":
                            ok = False
                    except Exception:
                        ok = False
                out["puntos"][path] = item
                if r.status != 200:
                    ok = False
        except Exception as e:
            out["puntos"][path] = {"error": str(e)}
            ok = False
    out["ok"] = ok
    return out

def main():
    resultados, problemas, decisiones = {}, [], []
    live = check_live()
    resultados["live"] = live
    if not live.get("ok"):
        problemas.append("live: despliegue no responde bien (%s)" % live.get("puntos"))
    for nombre, script in CHECKS:
        datos = run(script)
        resultados[nombre] = datos
        if not datos.get("ok", False):
            problemas.append("%s: no pasó" % nombre)
        for p in datos.get("problemas", []) or []:
            if isinstance(p, dict):
                problemas.append("%s: %s" % (nombre, p.get("archivo", p)))
            else:
                problemas.append("%s: %s" % (nombre, p))
        for d in datos.get("decisiones", []) or []:
            decisiones.append("%s: %s" % (nombre, d.get("titulo", d)))

    # pruebas automatizadas del backend (node --test)
    try:
        t = subprocess.run(["node", "--test", "tests/*.test.mjs"], capture_output=True, text=True,
                           cwd=ROOT, timeout=420)
        res = (t.stderr or "") + (t.stdout or "")
        import re
        m = re.search(r"ℹ pass (\d+)", res)
        f = re.search(r"ℹ fail (\d+)", res)
        tests = {"pasados": int(m.group(1)) if m else None,
                 "fallidos": int(f.group(1)) if f else None,
                 "ok": t.returncode == 0}
    except Exception as e:
        tests = {"ok": False, "error": str(e)}

    ok = not problemas and all(v.get("ok") for v in resultados.values()) and tests.get("ok")
    out = {
        "fecha": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ok": ok,
        "problemas": problemas,
        "decisiones": decisiones,
        "checks": resultados,
        "tests_backend": tests,
    }
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"ok": ok, "problemas": problemas, "decisiones": decisiones,
                     "tests_backend": tests}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
