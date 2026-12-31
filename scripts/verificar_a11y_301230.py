import os, re, sys
from html.parser import HTMLParser

ROOT = "C:/Users/julii/hubie"


def check(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print(f"[no existe] {rel}")
        return
    t = open(p, encoding="utf-8", errors="replace").read()
    imgs = re.findall(r"<img\b[^>]*>", t, flags=re.I)
    no_alt = [i[:120] for i in imgs if not re.search(r"\balt\s*=", i, flags=re.I)]
    empty_buttons = re.findall(r"<button\b[^>]*>\s*</button>", t, flags=re.I)
    icon_buttons = re.findall(r"<button\b[^>]*aria-label\s*=\s*[\"'][^\"']+[\"'][^>]*>\s*</button>", t, flags=re.I)
    inputs = re.findall(r"<input\b[^>]*>", t, flags=re.I)
    unlabeled = []
    for inp in inputs:
        if re.search(r"type\s*=\s*[\"']?hidden", inp, flags=re.I):
            continue
        if re.search(r"aria-label\s*=", inp, flags=re.I) or re.search(r"aria-labelledby\s*=", inp, flags=re.I):
            continue
        unlabeled.append(inp[:140])
    # etiquetas asociadas por for/id
    labels = re.findall(r"<label\b[^>]*for\s*=\s*[\"']([^\"']+)[\"']", t, flags=re.I)
    ids = set(re.findall(r'\bid=["\']([^"\']+)["\']', t))
    missing_for = [l for l in labels if l not in ids]
    # inputs realmente sin etiqueta: ni aria-label/labelledby ni label[for] que apunte a su id
    unlabeled_labeled = []
    for inp in inputs:
        if re.search(r"type\s*=\s*[\"']?hidden", inp, flags=re.I):
            continue
        if re.search(r"aria-label\s*=", inp, flags=re.I) or re.search(r"aria-labelledby\s*=", inp, flags=re.I):
            continue
        m = re.search(r'id\s*=\s*["\']([^"\']+)["\']', inp, flags=re.I)
        if m and m.group(1) in labels:
            continue
        unlabeled_labeled.append(inp[:140])
    print(f"--- {rel} ---")
    print(f"  imgs={len(imgs)} sin_alt={len(no_alt)} botones_vacios={len(empty_buttons)} inputs={len(inputs)} inputs_sin_asociar={len(unlabeled_labeled)} labels_for_sin_id={len(missing_for)}")
    for x in no_alt[:3]:
        print("   IMG sin alt:", x)
    for x in unlabeled_labeled[:3]:
        print("   INPUT sin etiqueta:", x)
    if missing_for[:3]:
        print("   LABEL for inexistente:", missing_for[:3])


check("madre/app.html")
check("app/index.html")
check("index.html")
check("suite.html")