import os, re, json, subprocess, sys

ROOT = "C:/Users/julii/hubie"
IGNORE = {"node_modules", ".git", "__pycache__", ".pytest_cache", ".wrangler", "backup"}

def walk():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in IGNORE]
        for f in filenames:
            p = os.path.join(dirpath, f)
            out.append(p)
    return out

files = walk()
total_bytes = 0
html_files = js_files = css_files = json_files = 0
lines_total = 0
rows = []
for p in sorted(files):
    try:
        b = os.path.getsize(p)
        with open(p, "rb") as fh:
            n = sum(1 for _ in fh)
    except Exception:
        continue
    total_bytes += b
    lines_total += n
    ext = os.path.splitext(p)[1].lower()
    if ext == ".html": html_files += 1
    elif ext == ".js": js_files += 1
    elif ext == ".css": css_files += 1
    elif ext == ".json": json_files += 1
    rows.append((os.path.relpath(p, ROOT), b, n))

print("TOTAL_FILES", len(files))
print("TOTAL_BYTES", total_bytes)
print("TOTAL_LINES", lines_total)
print("HTML", html_files, "JS", js_files, "CSS", css_files, "JSON", json_files)
print("TOP_FILES")
for r, b, n in sorted(rows, key=lambda x: -x[1])[:25]:
    print(f"{b:>8} {n:>6} {r}")

# JSON validity
bad = []
json_count = 0
for p in files:
    if os.path.splitext(p)[1].lower() != ".json":
        continue
    json_count += 1
    try:
        json.load(open(p, encoding="utf-8"))
    except Exception as e:
        bad.append((os.path.relpath(p, ROOT), str(e)[:120]))
print("JSON_FILES", json_count, "INVALID", len(bad))
for b in bad[:20]:
    print("INVALID_JSON", b)

# duplicate IDs in HTML
dup_ids = []
for p in files:
    if os.path.splitext(p)[1].lower() != ".html":
        continue
    txt = open(p, encoding="utf-8", errors="ignore").read()
    ids = re.findall(r'\bid=["\']([^"\']+)["\']', txt)
    seen = {}
    for i in ids:
        seen[i] = seen.get(i, 0) + 1
    dups = [k for k, v in seen.items() if v > 1]
    if dups:
        dup_ids.append((os.path.relpath(p, ROOT), dups[:10]))
print("HTML_WITH_DUP_IDS", len(dup_ids))
for d in dup_ids[:15]:
    print("DUP_ID", d)

# images without alt
noalt = []
for p in files:
    if os.path.splitext(p)[1].lower() != ".html":
        continue
    txt = open(p, encoding="utf-8", errors="ignore").read()
    for m in re.finditer(r"<img\b([^>]*)>", txt, re.I | re.S):
        tag = m.group(1)
        if "alt=" not in tag:
            noalt.append((os.path.relpath(p, ROOT), tag[:80]))
print("IMG_NO_ALT", len(noalt))
for n in noalt[:10]:
    print("NOALT", n)

# JS syntax check
js_ok = 0
js_bad = []
for p in files:
    if os.path.splitext(p)[1].lower() != ".js":
        continue
    r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
    if r.returncode == 0:
        js_ok += 1
    else:
        js_bad.append((os.path.relpath(p, ROOT), r.stderr.strip().splitlines()[0][:150]))
print("JS_SYNTAX_OK", js_ok, "BAD", len(js_bad))
for b in js_bad[:10]:
    print("JS_SYNTAX_BAD", b)

# CSS unused custom properties (rough: check var(--x) definitions vs usage in css+js)
defined = {}
used = set()
for p in files:
    e = os.path.splitext(p)[1].lower()
    if e not in (".css", ".js", ".html"):
        continue
    try:
        t = open(p, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    if e == ".css":
        for m in re.finditer(r"(--[a-zA-Z0-9-]+)\s*:", t):
            defined.setdefault(m.group(1), os.path.relpath(p, ROOT))
    for m in re.finditer(r"var\(--([a-zA-Z0-9-]+)\)", t):
        used.add("--" + m.group(1))
unused = sorted(set(defined) - used)
print("CSS_VARS_DEFINED", len(defined), "UNUSED", len(unused))
print("UNUSED_CSS_VARS", unused[:30])
print("UNUSED_DETAIL", [(v, defined[v]) for v in unused[:30]])
