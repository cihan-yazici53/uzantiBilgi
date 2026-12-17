import json
from functools import lru_cache
from pathlib import Path

if __package__:
    from .strings import language, messages, translation
else:
    from strings import language, messages, translation


_active = {}

def use_catalog(lang, data):
    _active.clear()
    if data is not None:
        _active[lang] = data
    catalog.cache_clear()

@lru_cache(maxsize=3)
def catalog(code="tr"):
    lang = language(code)
    if lang in _active:
        return _active[lang]
    pack = translation(lang)
    filename = "data.en.json" if pack else "data.json" if lang == "tr" else f"data.{lang}.json"
    data = {}
    rows = json.loads(Path(__file__).with_name(filename).read_text("utf-8"))
    extra = messages(lang)["extra"]
    for i, (ext, name, kind, detail, app) in enumerate(rows):
        source = ("Uzantı Bilgi 1.1" if i < 551 else "FreeDesktop" if "MIME:" in detail
                  else "GitHub Linguist" if app.startswith(("Metni incelemek", "Inspect as text", "Para leer el texto")) else extra)
        if pack:
            if detail in pack["details"]:
                detail = pack["details"][detail]
            elif kind in pack["templates"] and source == "GitHub Linguist":
                detail = name + " — " + pack["templates"][kind]
            kind = pack["types"].get(kind, kind)
            app = pack["apps"].get(app, app)
        data.setdefault(ext, []).append((name, kind, detail, app, source))
    additions = json.loads(Path(__file__).with_name("extra.json").read_text("utf8"))
    data["qoi"] = [tuple(row) for row in additions["qoi"][lang]]
    templates = ("tar.gz","png","glb","mp4","txt","wav","eml","xml","json","zip")
    for ext, (mime, index) in additions["types"].items():
        kind = data[templates[index]][0][1]
        app = "Visual Studio Code, Notepad++" if index == 7 else data["tar.gz"][0][3]
        detail = additions["phrases"][lang][index] + " MIME: " + mime
        data[ext] = [(mime, kind, detail, app, "mime-db / IANA")]
    return data

def normalize(value, code="tr"):
    leaf = value.strip().strip('"').replace(chr(92), "/").split("/")[-1]
    leaf = leaf.replace("İ", "i").replace("ı", "i").lower().removeprefix("*.").lstrip(".")
    if not leaf or leaf.endswith("."):
        return ""
    parts = leaf.split(".")
    for i in range(max(0, len(parts)-4), len(parts)-1):
        suffix = ".".join(parts[i:])
        if suffix in catalog(code):
            return suffix
    return parts[-1]

def search(value, code="tr"):
    lang = language(code)
    ui = messages(lang)
    key = normalize(value, lang)
    if not key:
        return ui["empty"]
    data = catalog(lang)
    if key not in data:
        similar = sorted(k for k in data if k.startswith(key))
        if not similar:
            return ui["missing"]
        return ui["suggest"].format(min(25, len(similar)), len(similar)) + ": " + ", ".join(similar[:25])
    rows = data[key]
    lines = [f"{ui['ext']}: .{key}"]
    if len(rows) > 1:
        lines.append(ui["count"].format(len(rows)))
    for i, row in enumerate(rows, 1):
        if len(rows) > 1:
            lines.append("\n" + ui["meaning"].format(i))
        lines.extend(f"{ui[label]}: {value}" for label, value in
                     zip(("name", "type", "detail", "app", "source"), row))
    lines.append("\n" + ui["safety"])
    return "\n".join(lines)
