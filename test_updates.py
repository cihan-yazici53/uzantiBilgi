"""Offline tests. Run after signing local-catalog/catalog-4.ubcat."""
from pathlib import Path
import tempfile, sys
from unittest.mock import patch
sys.path.insert(0,'addon/globalPlugins/uzantiBilgi')
import updates as u
import lookup as lk
from strings import SUPPORTED
from cryptography.exceptions import InvalidSignature

folder=Path('local-catalog')
blob=(folder/'catalog-4.ubcat').read_bytes()
header=(folder/'latest.signed').read_bytes()
assert blob.startswith(header+b'\n')
for lang in SUPPORTED:
    v,rows=u.parse(blob,lang)
    assert v==4 and len(rows)==2931 and sum(map(len,rows.values()))==3195
    assert set(lk.catalog(lang)).issubset(rows)
    lk.use_catalog(lang,rows)
    assert "PKIX Attribute Certificate" in lk.search("sample.ac",lang)
    lk.use_catalog(lang,None)
    assert "PKIX Attribute Certificate" not in lk.search("sample.ac",lang)
print("Signed update search and rollback",len(SUPPORTED))
with tempfile.TemporaryDirectory() as tmp:
    db=u.Store(tmp,'tr')
    assert u.ONLINE and not db.state['weekly']
    calls=[]
    def fake(name,limit):
        calls.append(name)
        return (folder/name).read_bytes()
    db.save(weekly=True)
    assert db.due(1000000)
    assert db.check(fake,1000000)=='updated'
    assert calls==['latest.signed','catalog-4.ubcat']
    assert not db.due(1000000+u.WEEK-1) and db.due(1000000+u.WEEK)
    assert db.check(fake,1000000+u.WEEK)=='same' and len(calls)==3
    assert db.install(blob)=='same'
    assert u.Store(tmp,'es').data['mpg4'][1][0]=='MPEG-4 video'
    for bad in (b'',blob[:-4],blob+b'x',blob[:144]+b'0'+blob[145:],
                b'ff'*64+header[128:]+b'\n'+blob[len(header)+1:],b'0'*(u.HEADER_LIMIT+1)):
        try:
            db.install(bad)
        except (ValueError,InvalidSignature,KeyError):
            pass
        else:
            raise AssertionError('Tampering accepted')
    assert db.state['current']==4 and db.data.get('qoi')
    db.path(4).write_bytes(blob[:-3])
    recovered=u.Store(tmp,'tr')
    assert recovered.recovered and recovered.data is None and recovered.state['current']==3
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
    assert u.Store(tmp,'tr').state['current']==3
    try:
        recovered.check(lambda n,l: (_ for _ in ()).throw(TimeoutError()))
    except TimeoutError:
        pass
    assert recovered.state['current']==3
print('OK: metadata-only check, weekly timer, no network, restart, damaged file recovery, tampering, disk failure, timeout')


with tempfile.TemporaryDirectory() as tmp:
    db = u.Store(tmp, 'tr')
    db.save(current=2,previous=1,weekly=True)
    migrated = u.Store(tmp,'tr')
    assert migrated.state['current']==3 and migrated.state['previous']==0
    assert migrated.state['weekly'] and not migrated.recovered
    assert migrated.install((folder/'catalog-2.ubcat').read_bytes())=='older'
    assert migrated.check(fake,1000000)=='updated'
    assert migrated.rollback()=='restored' and not migrated.state['weekly']
    assert not migrated.due(2000000)
print('Migration and previous release checks passed')
