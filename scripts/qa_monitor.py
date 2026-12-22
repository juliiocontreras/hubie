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
]

def run(script):
    try:
        r = subprocess.run([sys.executable, script], capture_output=True, text=True, cwd=ROOT, timeout=180)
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

def main():
    resultados, problemas, decisiones = {}, [], []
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
