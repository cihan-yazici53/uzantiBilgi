import hashlib,json, tempfile,zipfile
from pathlib import Path
from unittest.mock import patch
import monthly_catalog as task
from updates import parse
from strings import SUPPORTED
def verify(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        data=z.read('changes.json')
        meta=json.loads(z.read('metadata.json'))
        assert hashlib.sha256(data).hexdigest()==meta['changes_sha256']
        records=json.loads(data)
        assert len(set(r['extension'] for r in records))==len(records)
        for r in records:
            assert set(r['translations'])==SUPPORTED
            assert all(rows and all(len(row)==5 and all(row) for row in rows) for rows in r['translations'].values())
        return meta,records
def check():
    with tempfile.TemporaryDirectory() as tmp:
        output=Path(tmp)
        old=task.OUT/'bekleyen.json'
        (output/old.name).write_bytes(old.read_bytes())
        with patch.object(task,'OUT',output):
            task.run()
            meta,changes=verify(next(output.glob('*.zip')))
            assert not meta['new']
            saved=(output/old.name).read_bytes()
            with patch.object(task,'fetch',side_effect=TimeoutError()):
                try:task.run()
                except TimeoutError:pass
                else:raise AssertionError()
            assert (output/old.name).read_bytes()==saved
            print('Repeat scan and offline failure OK')
        # Test candidate imports using a temporary in-memory key, never the publishing key.
        from publisher import package
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        key=Ed25519PrivateKey.generate()
        _,blob=package(meta['base']+1,changes,key)
        with patch.object(Path,'read_text',return_value=key.public_key().public_bytes_raw().hex()):
            for lang in SUPPORTED:
                v,rows=parse(blob,lang)
                assert 'qoi' in rows and set(meta['candidates']).issubset(rows)
            print(len(SUPPORTED),'language catalogs parsed',len(rows),'extensions')
if __name__=='__main__':check()

