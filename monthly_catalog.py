"""Run with .test/Scripts/python.exe. Only downloads public reference data.
Never imports the publisher, signs data or updates installed catalogs.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.request import Request, urlopen
from zipfile import ZipFile, ZIP_DEFLATED
import yaml

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'AylikTarama'
sys.path.insert(0,str(ROOT/'addon/globalPlugins/uzantiBilgi'))
from strings import SUPPORTED
from lookup import catalog
from updates import parse

DB = 'https://raw.githubusercontent.com/jshttp/mime-db/master/'
LING = 'https://raw.githubusercontent.com/github-linguist/linguist/main/lib/linguist/languages.yml'
IANA = 'https://www.iana.org/assignments/media-types/'
GROUPS = ['application','image','model','video','text','audio','message']
SOURCES = {'mime-db':DB+'db.json','license':DB+'LICENSE','linguist':LING,
           **{k:IANA+k+'.csv' for k in GROUPS}}
EXT = re.compile(r'[a-z0-9_+-]+(?:[.][a-z0-9_+-]+){0,3}')
def read(p):
    return json.loads(p.read_text('utf8'))
def encode(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def fetch(key):
    for attempt in range(3):
        try:
            with urlopen(Request(SOURCES[key],headers={'User-Agent':'UzantiBilgiCatalogReview/1'}),timeout=15) as f:
                data=f.read(8000001)
            if not 100<len(data)<=8000000:
                raise ValueError('Kaynak boyutu geçersiz')
            return data.decode('utf-8-sig')
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)

def baseline():
    latest=ROOT/'local-catalog/latest.signed'
    from updates import verify_header
    head=latest.read_bytes()
    version=verify_header(head)['version']
    blob=(latest.parent/f'catalog-{version}.ubcat').read_bytes()
    if not blob.startswith(head+b'\n'):raise ValueError('Katalog sürüm bilgisi eşleşmiyor')
    # Carry forward every record, including earlier approved additions.
    additions={}
    known=None
    for lang in sorted(SUPPORTED):
        _,data=parse(blob,lang)
        if known is None:known=set(data)
        if set(data)!=known:raise ValueError('Katalog dilleri eşleşmiyor')
        base=catalog(lang)
        for ext,rows in data.items():
            if ext not in base or [list(r) for r in base[ext]]!=rows:
                additions.setdefault(ext,{'extension':ext,'translations':{}})['translations'][lang]=rows
    return version,known,additions,hashlib.sha256(blob).hexdigest()

def discover(raw,known):
    valid=set()
    for k in GROUPS:
        types={r['Template'].strip().lower() for r in csv.DictReader(io.StringIO(raw[k])) if r.get('Template')}
        if not types or not any(n.startswith(k+'/') for n in types):
            raise ValueError(k+' IANA kaydı okunamadı')
        valid.update(types)
    mime=json.loads(raw['mime-db'])
    ling=yaml.safe_load(raw['linguist'])
    if len(mime)<1500 or len(ling)<500:raise ValueError('Eksik kaynak verisi')
    found={}
    skipped=set()
    def add(ext,tag,kind,source):
        ext=ext.lower()
        if ext in known:return
        if not EXT.fullmatch(ext) or len(ext)>64 or len(tag)>150 or not tag.isprintable():return
        found.setdefault(ext,set()).add((tag,kind,source))
    for tag,row in mime.items():
        tag=tag.lower()
        if row.get('source')!='iana':continue
        if tag=='application/octet-stream':
            skipped.update(e for e in row.get('extensions',[]) if e not in known)
            continue
        if tag not in valid:
            skipped.update(e for e in row.get('extensions',[]) if e not in known)
            continue
        group=tag.split('/')[0]
        kind=GROUPS.index(group)
        for end,num in [('+xml',7),('+json',8),('+zip',9)]:
            if tag.endswith(end):kind=num
        for ext in row.get('extensions',[]):
            add(ext,tag,kind,'mime-db / IANA')
    for name,row in ling.items():
        for ext in row.get('extensions',[]):
            if ext.startswith('.'):
                add(ext[1:],name,{'programming':10,'data':11,'markup':12,'prose':13}[row['type']],'GitHub Linguist')
    return {k:sorted(v) for k,v in sorted(found.items())},sorted(skipped-set(found))

def prepare(found):
    phrases=read(ROOT/'sources/monthly-phrases.json')
    template=['tar.gz','png','glb','mp4','txt','wav','eml','xml','json','zip','py','json','html','txt']
    output={k:{'extension':k,'translations':{}} for k in found}
    for lang in sorted(SUPPORTED):
        data=catalog(lang)
        for ext,candidates in found.items():
            rows=[]
            for tag,kind,source in candidates:
                detail=phrases[lang][kind]
                if kind<10:detail+=' MIME: '+tag
                app=data['tar.gz'][0][3]
                if kind in (7,8,10,11,12,13):app='Visual Studio Code, Notepad++'
                row=[tag,data[template[kind]][0][1],detail,app,source]
                if not all(x.strip() and len(x)<=4096 and x.isprintable() for x in row):
                    if not all(x.strip() and len(x)<=4096 and all(c not in x for c in '\0\n\r\t') for x in row):
                        raise ValueError((ext,lang))
                rows.append(row)
            if not 1<=len(rows)<=64:raise ValueError(ext)
            output[ext]['translations'][lang]=rows
    return output

def run():
    OUT.mkdir(exist_ok=True)
    now=datetime.now()
    version,known,carry,digest=baseline()
    with ThreadPoolExecutor(max_workers=4) as pool:
        raw=dict(zip(SOURCES,pool.map(fetch,SOURCES)))
    found,held=discover(raw,known)
    state=OUT/'bekleyen.json'
    old=read(state) if state.exists() else {}
    previous={k:[tuple(x) for x in v] for k,v in old.items() if k not in known}
    fresh=sorted(set(found)-set(previous))
    changed=sorted(k for k in found if k in previous and found[k]!=previous[k])
    review=sorted(set(previous)-set(found))
    pending={**previous,**found}
    conflict=[k for k in found if len(found[k])>1]
    output=prepare(found)
    for k,obj in output.items():
        assert k not in known and set(obj['translations'])==SUPPORTED
    changes=[v for k,v in sorted({**carry,**output}.items())]
    payload=encode(changes)
    sha=hashlib.sha256(payload).hexdigest()
    report=['Uzantı Bilgi — Aylık katalog incelemesi',now.strftime('%d.%m.%Y %H:%M'),
            f'İmzalı yerel katalog {version} sürümünde {len(known)} uzantı var.',
            f'İlk kez görülen aday sayısı {len(fresh)}. Bu ay kaynak eşleştirmesi değişen aday sayısı {len(changed)}.',
            f'Toplu inceleme için {len(found)} uzantı ve {sum(map(len,found.values()))} anlam hazırlandı.',
            f'Bunların {len(conflict)} tanesi birden çok anlam içeriyor. Onaylanırsa toplam {len(known)+len(found)} uzantı olacak.',
            f'Bu taramada doğrulanamayan {len(held)} uzantı ve kaynağı değişen {len(review)} eski aday paketin dışında tutuldu.',
            'Kayıtlar teknik biçim adlarını ve dile göre kısa tür açıklamalarını içerir. Her biçimin uygulama desteği elle doğrulanmamıştır.',
            'Paket inceleme içindir. İmzalanmadı, kurulmadı veya yayımlanmadı.',
            'Önceki kayıtlardan gelen eklemeler güncelleme dosyasında korunur.',
            'Aday içerik SHA-256 '+sha,'','Yeni adaylar',', '.join(fresh) or 'Yok',
            '','Birden fazla olası anlam',', '.join(conflict) or 'Yok','','Kaynağı artık bulunamayanlar',', '.join(review) or 'Yok',
            '','Kaynak karşılaştırmasında dışarıda bırakılanlar',', '.join(held) or 'Yok','','Tüm adaylar']
    for k,rows in found.items():
        report.append('.'+k+' — '+' / '.join(r[0]+' ('+r[2]+')' for r in rows))
    report.extend(['','Kaynaklar',*SOURCES.values()])
    note='\n'.join(report)+'\n'
    meta={'time':now.isoformat(),'base':version,'base_sha256':digest,'changes_sha256':sha,
          'new':fresh,'changed':changed,'held':held,'unconfirmed':review,'candidates':found,
          'sources':{k:[SOURCES[k],hashlib.sha256(v.encode()).hexdigest()] for k,v in raw.items()}}
    archive=OUT/(now.strftime('%Y-%m')+'-'+sha[:12]+'.zip')
    if not archive.exists():
        tmp=archive.with_suffix('.tmp')
        with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
            z.writestr('rapor.txt',note.encode('utf-8-sig'))
            z.writestr('changes.json',payload)
            z.writestr('metadata.json',encode(meta))
            z.writestr('LICENSE-mime-db.txt',raw['license'])
            z.write(ROOT/'sources/Linguist.txt','LICENSE-Linguist.txt')
        with ZipFile(tmp) as z:
            assert z.testzip() is None and z.read('changes.json')==payload
        os.replace(tmp,archive)
    for target,content in [(state,encode(pending)),(OUT/'Son-Rapor.txt',note.encode('utf-8-sig'))]:
        tmp=target.with_suffix('.part')
        tmp.write_bytes(content)
        os.replace(tmp,target)
    print('\n'.join(report[:8]))
    print(archive)
if __name__=='__main__':
    run()

