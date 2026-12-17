from pathlib import Path
import sys, json
sys.path.insert(0, 'addon/globalPlugins/uzantiBilgi')
from lookup import catalog, search, normalize
data=catalog()
additions=set(json.loads(Path('addon/globalPlugins/uzantiBilgi/extra.json').read_text('utf8'))['types'])|{'qoi'}
assert len(data)==2929 and sum(map(len,data.values()))==3191
base=json.loads(Path('sources/original.json').read_text('utf8'))
assert len(base)==551
for ext,*row in base:
    assert list(data[ext][0][:4])==row
for k, records in data.items():
    for value in (k, '.'+k,'*.'+k,k.upper(),'rapor.'+k):
        assert normalize(value)==k,(value,normalize(value))
        result=search(value)
        assert all(all(field in result for field in row) for row in records)
assert 'MPEG-1' in search('MP3')
assert 'Kayıt bulunamadı' in search('xyz999888')
assert 'öneri' in search('docx'[:2]) or 'do' in data
assert 'Bir uzantı' in search('')
assert 'olası anlam' in search('inc')
print(len(data),sum(map(len,data.values())),len(data)*5)

from strings import messages,language
import ast
root=Path("addon/globalPlugins/uzantiBilgi")
plugin=ast.parse((root/"__init__.py").read_text("utf8"))
func=next(f for f in ast.walk(plugin) if isinstance(f,ast.FunctionDef) and f.name=="script_openLookup")
assert {kw.arg for kw in func.decorator_list[0].keywords}=={'description','category'}
assert messages('tr_TR')['query'].replace('&','')=='Uzantı ara'
for code,lang in [('en_US','en'),('es-MX','es'),('tr_TR','tr'),('fr_FR','fr'),('xx','en'),('es_ES','es')]:
    assert language(code)==lang
    assert messages(code)==messages(lang)
    assert search('mp3',code)==search('mp3',lang)
    assert search('',code)==messages(lang)['empty']
    assert search('zzzz000',code)==messages(lang)['missing']
    assert messages(lang)['safety'] in search('udf',code)
    assert messages(lang)['count'].format(2) in search('udf',code)
for lang in ['en','es']:
    localized=catalog(lang)
    assert localized.keys()==data.keys()
    for k,rows in data.items():
        assert [r[0] for r in rows]==[r[0] for r in localized[k]]
        for value in (k, '.'+k,'*.'+k,k.upper(),'rapor.'+k):
            result=search(value,lang)
            assert all(all(field.strip() and field in result for field in row) for row in localized[k]),(lang,k)
            assert not any(s in result for s in ('Uzantı:', 'Açıklama:', 'Kayıt bulunamadı', 'Ek katalog','<unk>')),(lang,k)
    print(lang,'OK',len(localized)*5)

LOCALES = ['en', 'af_ZA', 'am', 'an', 'ar', 'bg', 'bs', 'ca', 'ckb', 'cs', 'da', 'de', 'de_CH', 'el', 'es', 'es_CO', 'fa', 'fi', 'fr', 'ga', 'gl', 'he', 'hi', 'hr', 'hu', 'id', 'is', 'it', 'ja', 'ka', 'km', 'kmr', 'kn', 'ko', 'ky', 'lt', 'mk', 'mn', 'my', 'nb_NO', 'ne', 'nl', 'nn_NO', 'pa', 'pl', 'pt_BR', 'pt_PT', 'ro', 'ru', 'sk', 'sl', 'so', 'sq', 'sr', 'sv', 'ta', 'th', 'tr', 'uk', 'ur', 'vi', 'zh_CN', 'zh_HK', 'zh_TW']
from strings import translation
english=catalog("en")
total=0
for locale in LOCALES:
    code=language(locale)
    assert code!='en' or locale=='en'
    ui=messages(locale)
    assert set(ui)==set(messages("en")) and all(x.strip() for x in ui.values())
    assert (Path("addon/doc")/locale/"readme.html").exists()
    meta=Path("addon/locale")/locale/"manifest.ini" if locale!='en' else Path("addon/manifest.ini")
    assert ui["title"] in meta.read_text('utf8'),locale
    assert '{' not in ui['suggest'].format(1,2)
    assert ui['missing']==search('zzzz9999',code)
    assert ui['empty']==search('',code)
    assert 'UYAP' in search('udf',code)
    rows=catalog(code)
    assert rows.keys()==english.keys()
    for key, entries in rows.items():
        assert [r[0] for r in entries]==[r[0] for r in english[key]]
        result=search('file.'+key,code)
        assert result.startswith(ui['ext']) and ui['safety'] in result,(locale,key)
        assert all(all(x.strip() and x in result for x in row) for row in entries),(locale,key)
        if translation(code) and key not in additions:
            for name,kind,detail,app,source in english[key]:
                assert detail in translation(code)['details'] or source=='GitHub Linguist',(locale,key,detail)
        total+=1
print('Locale search checks:',total,'NVDA locales:',len(LOCALES))
