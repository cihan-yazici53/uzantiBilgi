"""Signed data only. The installed Python code and UI resources never change."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import time
import zipfile
from urllib.request import Request, build_opener, HTTPRedirectHandler

if __package__:
    from .strings import SUPPORTED
else:
    from strings import SUPPORTED

PREFIX = b"uzantiBilgi.catalog.v1:"
BUNDLED = 3
WEEK = 7 * 86400
LIMIT = 32 * 1024 * 1024
HEADER_LIMIT = 1024
ONLINE = True
HOST = "https://raw.githubusercontent.com/cihan-yazici53/uzantiBilgi/refs/heads/main/local-catalog/"
ISSUES = "https://github.com/cihan-yazici53/uzantiBilgi/issues/new"

def verify_header(header):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if len(header)>HEADER_LIMIT:
        raise ValueError("Header too long")
    signature, manifest = header.split(b" ", 1)
    key = bytes.fromhex(Path(__file__).with_name("catalog-key.txt").read_text("ascii"))
    Ed25519PublicKey.from_public_bytes(key).verify(bytes.fromhex(signature.decode("ascii")), PREFIX+manifest)
    info=json.loads(manifest)
    if (info["schema"] != 1 or type(info["version"]) is not int or not 1 < info["version"] < 2**31
            or type(info["size"]) is not int or not 0 < info["size"] < LIMIT
            or not re.fullmatch("[0-9a-f]{64}",info["sha256"])):
        raise ValueError("Invalid metadata")
    return info

def parse(blob, lang):
    if len(blob)>LIMIT+HEADER_LIMIT+1 or lang not in SUPPORTED:
        raise ValueError("Size or locale")
    header, payload=blob.split(b"\n",1)
    info=verify_header(header)
    if len(payload)!=info["size"] or hashlib.sha256(payload).hexdigest()!=info["sha256"]:
        raise ValueError("Digest mismatch")
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if sorted(z.namelist())!=sorted(k+'.json' for k in SUPPORTED):
            raise ValueError("Unexpected files")
        name=lang+'.json'
        if z.getinfo(name).file_size>16*1024*1024:
            raise ValueError("Oversize")
        data=json.loads(z.read(name).decode("utf8"))
    if not isinstance(data,dict) or not 2929<=len(data)<=60000:
        raise ValueError("Incomplete catalog")
    for ext,rows in data.items():
        if not re.fullmatch(r'[a-z0-9_+.\-]{1,100}',ext) or not isinstance(rows,list) or not 1<=len(rows)<=64:
            raise ValueError("Invalid extension")
        for row in rows:
            if not isinstance(row,list) or len(row)!=5 or not all(isinstance(s,str) and s.strip() and len(s)<=4096 and '\0' not in s for s in row):
                raise ValueError("Invalid record")
    return info['version'], data

def read_local(path):
    with Path(path).open("rb") as f:
        return f.read(LIMIT+HEADER_LIMIT+2)

def atomic(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError("Unexpected redirect")

def download(name,limit):
    if not ONLINE:
        raise RuntimeError("Local build")
    req=Request(HOST+name,headers={"User-Agent":"uzantiBilgi-catalog/1","Cache-Control":"no-cache"})
    with build_opener(NoRedirect()).open(req,timeout=12) as f:
        result=f.read(limit+1)
    if not result or len(result)>limit:
        raise ValueError("Download length")
    return result

class Store:
    def __init__(self,folder,lang):
        self.folder=Path(folder)
        self.lang=lang
        self.statefile=self.folder/"state.json"
        self.state=dict(current=BUNDLED,previous=0,weekly=False,checked=0)
        self.recovered=False
        self.data=None
        if self.statefile.exists():
            try:
                cfg=json.loads(self.statefile.read_text('utf8'))
                if not all(type(cfg[k]) is int and 0<=cfg[k]<2**40 for k in ('current','previous','checked')) or type(cfg['weekly']) is not bool:
                    raise ValueError()
                self.state.update({k:cfg[k] for k in self.state})
                if self.state['current'] <= BUNDLED:
                    self.state.update(current=BUNDLED,previous=0)
                elif self.state['previous'] and self.state['previous'] < BUNDLED:
                    self.state['previous']=BUNDLED
                self.data=self.load(self.state['current'])
            except Exception:
                self.recovered=True
                try:
                    self.data=self.load(self.state['previous'])
                    self.state['current']=self.state['previous']
                except Exception:
                    self.state['current']=BUNDLED
                self.state.update(previous=0,weekly=False)
                try:
                    self.save()
                except OSError:
                    pass

    def path(self,v):
        return self.folder/f"catalog-{v}.ubcat"

    def load(self,v):
        if v==BUNDLED:
            return None
        if v<BUNDLED:
            raise ValueError("No backup")
        version,data=parse(read_local(self.path(v)),self.lang)
        if version!=v:
            raise ValueError("Unexpected version")
        return data

    def save(self,**changes):
        new=dict(self.state,**changes)
        atomic(self.statefile,json.dumps(new).encode())
        self.state=new

    def install(self,blob):
        header=blob.split(b"\n",1)[0]
        if verify_header(header)["version"] < BUNDLED:
            return "older"
        version,data=parse(blob,self.lang)
        current=self.state['current']
        if version<=current:
            return "same" if version==current else "older"
        old=self.state['previous']
        atomic(self.path(version),blob)
        self.save(previous=current,current=version)
        self.data=data
        if old>BUNDLED and old not in (version,current):
            try:
                self.path(old).unlink(missing_ok=True)
            except OSError:
                pass
        return "updated"

    def rollback(self):
        prev=self.state['previous']
        if not prev:
            return "noBackup"
        data=self.load(prev)
        self.save(current=prev,previous=0,weekly=False)
        self.data=data
        return "restored"

    def due(self, now):
        elapsed=now-self.state["checked"]
        return self.state['weekly'] and (elapsed>=WEEK or elapsed<0)

    def check(self,fetch=download,now=None):
        if fetch is download and not ONLINE:
            return "offline"
        signed=fetch('latest.signed',HEADER_LIMIT)
        info=verify_header(signed)
        version=info['version']
        if version>self.state['current']:
            blob=fetch(f'catalog-{version}.ubcat',info['size']+len(signed)+1)
            if not blob.startswith(signed+b'\n'):
                raise ValueError("Wrong version")
            status=self.install(blob)
        else:
            status="same" if version==self.state['current'] else "older"
        self.save(checked=int(time.time() if now is None else now))
        return status

