"""Local Windows publisher. Never ship the protected private key in a package."""
from pathlib import Path
import os, sys, json, io, zipfile, hashlib, argparse
import win32crypt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
root=Path(__file__).resolve().parent
plugin=root/'addon/globalPlugins/uzantiBilgi'
sys.path.insert(0,str(plugin))
from lookup import catalog
from strings import SUPPORTED
from updates import verify_header, parse, PREFIX, BUNDLED

def get_key():
    folder=Path(os.environ['LOCALAPPDATA'])/'UzantiBilgiPublisher'
    folder.mkdir(exist_ok=True)
    file=folder/'signing.dpapi'
    public=plugin/'catalog-key.txt'
    if not file.exists():
        if public.exists():
            raise RuntimeError("Original Windows signing key is missing. Do not silently rotate it.")
        key=Ed25519PrivateKey.generate()
        with file.open('xb') as stream:
            stream.write(win32crypt.CryptProtectData(key.private_bytes_raw(),'UzantiBilgi',None,None,None,1))
    raw=win32crypt.CryptUnprotectData(file.read_bytes(),None,None,None,1)[1]
    key=Ed25519PrivateKey.from_private_bytes(raw)
    encoded=key.public_key().public_bytes_raw().hex()
    if not public.exists():
        public.write_text(encoded,'ascii')
    if public.read_text('ascii').strip()!=encoded:
        raise RuntimeError("Unexpected signing key")
    return key

def package(version, additions, key):
    payload=io.BytesIO()
    with zipfile.ZipFile(payload,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for lang in sorted(SUPPORTED):
            data=dict(catalog(lang))
            for item in additions:
                ext=item['extension']
                data[ext]=item['translations'][lang]
            text=json.dumps(data,ensure_ascii=False,separators=(',',':'))
            entry=zipfile.ZipInfo(lang+'.json')
            z.writestr(entry,text.encode('utf8'),compress_type=zipfile.ZIP_DEFLATED)
    data=payload.getvalue()
    manifest=json.dumps(dict(schema=1,version=version,size=len(data),sha256=hashlib.sha256(data).hexdigest()),sort_keys=True,separators=(',',':')).encode()
    header=key.sign(PREFIX+manifest).hex().encode()+b' '+manifest
    return header, header+b'\n'+data

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('version',type=int)
    parser.add_argument('changes',type=Path)
    args=parser.parse_args()
    if args.version<=BUNDLED:parser.error('Increase the catalog version')
    key=get_key()
    header,blob=package(args.version,json.loads(args.changes.read_text('utf8')),key)
    meta=verify_header(header)
    for lang in SUPPORTED:
        parse(blob,lang)
    out=root/'local-catalog'
    out.mkdir(exist_ok=True)
    target=out/f'catalog-{args.version}.ubcat'
    if target.exists() and target.read_bytes()!=blob:
        raise ValueError('Version already in use. Increase version.')
    target.write_bytes(blob)
    (out/'latest.signed').write_bytes(header)
    print(meta, len(SUPPORTED))

