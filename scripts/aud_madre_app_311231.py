"""Auditoría profunda madre/app.html: IDs duplicados, referencias JS->HTML,
imágenes sin alt/loading, controles sin nombre, anclas rotas, form/validación.
Solo lectura. Salida por bloque."""
import os, re, sys, json
from html.parser import HTMLParser

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
HTML = os.path.join(ROOT, "madre", "app.html")

class Audit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = {}
        self.imgs = []
        self.controls = []
        self.links = []
        self.forms = 0
        self.scripts = 0
        self.styles = 0
        self._stack = []
        self._btn = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.setdefault(a["id"], []).append(tag)
        if tag == "img":
            self.imgs.append(a)
        if tag in ("button", "a", "input", "select", "textarea"):
            name = " ".join(filter(None, [a.get("aria-label"), a.get("title"), a.get("placeholder"), a.get("alt")]))
            if tag in ("button", "a") and not name and not a.get("href"):
                self.controls.append(("anon-clickable", tag, a.get("class", "")[:60]))
            if tag in ("input", "select", "textarea"):
                self.controls.append(("control", tag, a.get("id") or a.get("name") or a.get("type", "")))
            if tag == "a" and a.get("href"):
                self.links.append(a["href"])
        if tag == "form":
            self.forms += 1
        if tag == "script":
            self.scripts += 1
        if tag == "style":
            self.styles += 1
        if tag in ("button", "a", "input", "select", "textarea", "label", "option"):
            self._stack.append([tag, a])
    def handle_data(self, data):
        if self._stack and self._stack[-1][0] in ("button", "a", "label", "option"):
            self._stack[-1][1]["__text"] = (self._stack[-1][1].get("__text", "") + data).strip()
    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                el = self._stack.pop(i)
                if el[0] == "button" and not el[1].get("__text") and not el[1].get("aria-label") and not el[1].get("title"):
                    self.controls.append(("button-sin-texto", "button", el[1].get("class", "")[:60]))
                if el[0] == "a" and not el[1].get("__text") and not el[1].get("aria-label") and el[1].get("href"):
                    self.controls.append(("link-sin-texto", "a", el[1].get("href")))
                break

def main():
    src = open(HTML, encoding="utf-8").read()
    a = Audit()
    a.feed(src)

    dup = {k: v for k, v in a.ids.items() if len(v) > 1}
    print("== MADRE/app.html ==")
    print("tamaño:", len(src), "bytes | líneas:", src.count("\n") + 1)
    print("ids únicos:", len(a.ids), "| duplicados:", len(dup))
    for k, v in list(dup.items())[:20]:
        print("  DUP", k, v)
    print("imágenes:", len(a.imgs))
    sin_alt = [i for i in a.imgs if not i.get("alt")]
    print("  sin alt:", len(sin_alt))
    sin_lazy = [i for i in a.imgs if i.get("loading") != "lazy" and i.get("width") is None]
    print("  sin loading/width:", len(sin_lazy))
    for i in sin_alt[:10]:
        print("   ALT-FALTANTO:", i.get("src"), "| ancla:", i.get("class", "")[:50])
    print("controles anónimos/sin texto:", len(a.controls))
    for c in a.controls[:15]:
        print("  ", c)
    print("formularios:", a.forms, "| scripts:", a.scripts, "| estilos inline:", a.styles)
    print("enlaces internos:", len(a.links))
    rutas = set()
    for h in a.links:
        if h.startswith("#"):
            rutas.add(h[1:])
    faltan = [r for r in rutas if r and r not in a.ids]
    print("  anclas #sin-ids:", len(faltan), faltan[:10])

    # referencias getElementById en JS inline/externo
    js_ids = set(re.findall(r"getElementById\(['\"]([^'\"]+)['\"]\)", src))
    js_query = set(re.findall(r"querySelector(All)?\(['\"][^'\"]*#([^'\"\)]+)['\"]", src))
    ids_js = set(js_ids) | {b for _, b in js_query}
    faltan_js = sorted(i for i in ids_js if i not in a.ids)
    print("ids usados por JS pero ausentes en HTML:", len(faltan_js), faltan_js[:20])

    # clases CSS definidas vs usadas en este HTML
    css_paths = []
    for m in re.finditer(r'<link[^>]+href=["\']([^"\']+\.css)["\']', src):
        css_paths.append(os.path.join(ROOT, m.group(1).lstrip("/")))
    usado = set(re.findall(r"class=[\"'][^\"']*", src))
    clases_html = set()
    for m in re.finditer(r'class=["\']([^"\']*)["\']', src):
        for c in m.group(1).split():
            clases_html.add(c)
    for cp in css_paths:
        if not os.path.exists(cp):
            print("  CSS NO ENCONTRADO:", cp)
            continue
        css = open(cp, encoding="utf-8").read()
        definidas = set(re.findall(r"\.([A-Za-z0-9_-]+)", css))
        huérfanas = sorted(c for c in definidas if c not in clases_html and not c.startswith("--"))
        print(f"  CSS {os.path.basename(cp)}: {len(definidas)} clases | no usadas en esta página: {len(huérfanas)}")
        print("   ", huérfanas[:12])

if __name__ == "__main__":
    main()