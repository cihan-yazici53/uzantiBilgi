import json, re, yaml
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
src = Path('sources')
rows = json.loads((src/'original.json').read_text('utf8'))
original = {r[0] for r in rows}
def add(ext, name, kind, detail, app):
    if ext not in original and re.fullmatch(r'[a-z0-9_+-]+(?:[.][a-z0-9_+-]+)*',ext):
        row = [ext,name,kind,detail,app]
        if row not in rows:
            rows.append(row)
for line in (src/'extra.txt').read_text('utf8').splitlines():
    add(*line.split('|'))
for item in ET.parse(src/'mime.xml').getroot():
    mt = item.get('type')
    kind = mt.split('/')[0]
    title = item.findtext('{*}comment')
    tr = next((c.text for c in item.findall('{*}comment') if c.get('{http://www.w3.org/XML/1998/namespace}lang')=='tr'),None)
    if not tr or not title: continue
    for g in item.findall('{*}glob'):
        pat = g.get('pattern')
        if not pat.startswith('*.'): continue
        ext = pat[2:].lower()
        if any(r[0]==ext and 'MIME:' not in r[3] for r in rows): continue
        app = {'text':'Düz metin olarak incelemek için Not Defteri veya Visual Studio Code'}.get(kind,'Bu biçimi destekleyen bir uygulama gerekir.')
        add(ext,title,{'video':'Video','audio':'Ses','image':'Görsel','text':'Metin','font':'Yazı tipi','model':'3B model','message':'İleti'}.get(kind,'Dosya biçimi'),f'{tr}. MIME: {mt}',app)
for name,lang in yaml.safe_load((src/'languages.yml').read_text('utf8')).items():
    kind = {'data':'Veri','prose':'Metin','markup':'İşaretleme dili','programming':'Programlama dili'}[lang['type']]
    for ext in lang.get('extensions',[]):
        ext = ext[1:].lower()
        if any(r[0]==ext and name.lower() in r[1].lower() for r in rows): continue
        add(ext,name,kind,{'Veri':f'{name} biçiminde veri veya yapılandırma içerebilir.','Metin':f'{name} biçiminde yazılmış metin olabilir.','İşaretleme dili':f'{name} ile belge yapısı veya içerik tanımlar.','Programlama dili':f'{name} kaynak kodu olabilir. Kaynağını bilmediğiniz kodu çalıştırmayın.'}[kind],'Metni incelemek için Visual Studio Code veya Notepad++')
Path('addon/globalPlugins/uzantiBilgi/data.json').write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
print(len(rows),len(set(r[0] for r in rows)),Counter(r[0] for r in rows).most_common(4))
