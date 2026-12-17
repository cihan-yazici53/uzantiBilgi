"""Offline tests. Run after signing local-catalog/catalog-2.ubcat."""
from pathlib import Path
import tempfile, sys
from unittest.mock import patch
sys.path.insert(0,'addon/globalPlugins/uzantiBilgi')
import updates as u
import lookup as lk
from strings import SUPPORTED
from cryptography.exceptions import InvalidSignature

folder=Path('local-catalog')
blob=(folder/'catalog-2.ubcat').read_bytes()
header=(folder/'latest.signed').read_bytes()
assert blob.startswith(header+b'\n')
for lang in SUPPORTED:
    v,rows=u.parse(blob,lang)
    assert v==2 and len(rows)==2422
    assert set(lk.catalog(lang)).issubset(rows)
    lk.use_catalog(lang,rows)
    assert "Quite OK Image" in lk.search("photo.qoi",lang)
    lk.use_catalog(lang,None)
    assert "Quite OK Image" not in lk.search("photo.qoi",lang)
print("Signed update search and rollback",len(SUPPORTED))
with tempfile.TemporaryDirectory() as tmp:
    db=u.Store(tmp,'tr')
    assert db.check()=='offline' and not u.ONLINE
    calls=[]
    def fake(name,limit):
        calls.append(name)
        return (folder/name).read_bytes()
    db.save(weekly=True)
    assert db.due(1000000)
    assert db.check(fake,1000000)=='updated'
    assert calls==['latest.signed','catalog-2.ubcat']
    assert not db.due(1000000+u.WEEK-1) and db.due(1000000+u.WEEK)
    assert db.check(fake,1000000+u.WEEK)=='same' and len(calls)==3
    assert db.install(blob)=='same'
    assert u.Store(tmp,'es').data['qoi'][0][2].startswith('Imagen')
    for bad in (b'',blob[:-4],blob+b'x',blob[:144]+b'0'+blob[145:],
                b'ff'*64+header[128:]+b'\n'+blob[len(header)+1:],b'0'*(u.HEADER_LIMIT+1)):
        try:
            db.install(bad)
        except (ValueError,InvalidSignature,KeyError):
            pass
        else:
            raise AssertionError('Tampering accepted')
    assert db.state['current']==2 and db.data.get('qoi')
    db.path(2).write_bytes(blob[:-3])
    recovered=u.Store(tmp,'tr')
    assert recovered.recovered and recovered.data is None and recovered.state['current']==1
    assert recovered.install(blob)=='updated'
    assert recovered.rollback()=='restored'
    assert not recovered.state['weekly'] and not recovered.data
    assert recovered.rollback()=='noBackup'
    try:
        with patch('updates.atomic',side_effect=OSError('disk full')):
            recovered.install(blob)
    except OSError:
        pass
    else:
        raise AssertionError()
    assert u.Store(tmp,'tr').state['current']==1
    try:
        recovered.check(lambda n,l: (_ for _ in ()).throw(TimeoutError()))
    except TimeoutError:
        pass
    assert recovered.state['current']==1
print('OK: metadata-only check, weekly timer, no network, restart, damaged file recovery, tampering, disk failure, timeout')

