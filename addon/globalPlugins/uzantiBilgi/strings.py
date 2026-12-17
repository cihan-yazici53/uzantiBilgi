"""UI text selected from NVDA's active interface language."""
import json
from pathlib import Path
from functools import lru_cache

FOLDER = Path(__file__).with_name("translations")
SUPPORTED = frozenset("""af am an ar bg bs ca ckb cs da de el fa fi fr ga gl he hi hr hu id is it ja ka km kmr kn ko ky lt mk mn my nb ne nl nn pa pl pt pt_BR ro ru sk sl so sq sr sv ta th uk ur vi zh_CN zh_TW en tr es""".split())


def language(code):
    parts = (code or "").split(".")[0].replace("-", "_").lower().split("_")
    base = {"no":"nb", "iw":"he", "in":"id"}.get(parts[0], parts[0])
    if base == "zh":
        return "zh_TW" if set(parts[1:]) & {"hant","tw","hk","mo"} else "zh_CN"
    if base == "pt" and "br" in parts:
        return "pt_BR"
    return base if base in SUPPORTED else "en"


@lru_cache(maxsize=2)
def translation(code):
    lang = language(code)
    if lang in ("en","tr","es"):
        return None
    return json.loads((FOLDER / (lang + ".json")).read_text("utf-8"))


# English, Turkish, Spanish. Ampersands mark local dialog access keys only.
STRINGS = {
    "title": ("File Extension Lookup", "Dosya Uzantısı Bilgi", "Consulta de extensiones de archivo"),
    "script": ("Open File Extension Lookup", "Dosya Uzantısı Bilgi penceresini aç", "Abrir la consulta de extensiones de archivo"),
    "query": ("Search for an e&xtension", "&Uzantı ara", "Buscar una e&xtensión"),
    "find": ("&Search", "&Araştır", "&Buscar"),
    "result": ("&Result", "&Sonuç", "&Resultado"),
    "copy": ("&Copy", "&Kopyala", "&Copiar"),
    "help": ("Help (F1)", "Yardım (F1)", "Ayuda (F1)"),
    "close": ("Close", "Kapat", "Cerrar"),
    "helpTitle": ("File Extension Lookup help", "Dosya Uzantısı Bilgi yardımı", "Ayuda de consulta de extensiones"),
    "helpText": (
        "Type mp3 or .mp3 and press Enter. F6 switches between search and result. Ctrl+Shift+C copies the entire result. Escape clears the search. Press Escape again to close. Use Alt+X for the search field, Alt+S to search, Alt+R for the result and Alt+C to copy.",
        "mp3 veya .mp3 yazıp Enter’a basın. F6 ile arama ve sonuç arasında geçin. Ctrl+Shift+C tüm sonucu kopyalar. Esc aramayı temizler. Tekrar Esc pencereyi kapatır. Alt+U aramaya gider, Alt+A araştırır, Alt+S sonuca gider, Alt+K kopyalar.",
        "Escriba mp3 o .mp3 y pulse Intro. F6 alterna entre la búsqueda y el resultado. Ctrl+Mayús+C copia todo el resultado. Escape borra la búsqueda. Pulse Escape de nuevo para cerrar. Use Alt+X para ir al campo de búsqueda, Alt+B para buscar, Alt+R para ir al resultado y Alt+C para copiar."
    ),
    "first": ("Search first.", "Önce arama yapın.", "Realice una búsqueda primero."),
    "copied": ("Result copied.", "Sonuç kopyalandı.", "Resultado copiado."),
    "error": ("Clipboard unavailable.", "Pano kullanılamıyor.", "El portapapeles no está disponible."),
    "empty": ("Enter an extension.", "Bir uzantı girin.", "Escriba una extensión."),
    "missing": ("No match found. Check the spelling.", "Kayıt bulunamadı. Yazımı kontrol edin.", "No se encontraron resultados. Revise la ortografía."),
    "suggest": ("No exact match. Showing {0} of {1} suggestions", "Tam eşleşme bulunamadı. {1} öneriden {0} tanesi gösteriliyor", "Sin coincidencia exacta. Se muestran {0} de {1} sugerencias"),
    "ext": ("Extension", "Uzantı", "Extensión"),
    "count": ("{0} possible meanings.", "{0} olası anlam bulundu.", "Se encontraron {0} significados posibles."),
    "meaning": ("Meaning {0}", "{0}. anlam", "Significado {0}"),
    "name": ("English name", "İngilizce ad", "Nombre en inglés"),
    "type": ("Type", "Tür", "Tipo"),
    "detail": ("Description", "Açıklama", "Descripción"),
    "app": ("Applications", "Uygulama", "Aplicaciones"),
    "source": ("Source", "Kaynak", "Fuente"),
    "extra": ("Additional catalog", "Ek katalog", "Catálogo adicional"),
    "safety": ("An extension alone cannot confirm the contents or safety of a file.", "Uzantı tek başına dosyanın gerçek içeriğini veya güvenliğini kanıtlamaz.", "La extensión por sí sola no garantiza el contenido ni la seguridad del archivo."),
}


def messages(code):
    pack = translation(code)
    if pack:
        return pack["ui"]
    column = ("en", "tr", "es").index(language(code))
    return {key: options[column] for key, options in STRINGS.items()}

