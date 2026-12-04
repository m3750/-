"""Verify the real packaged deltas and both local mod directories together."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'pack/tools'))
from locations import select
from repair import KOREAN_DLL, MOD_DLL
from transaction import run

def main():
    with ZipFile(sys.argv[1]) as archive:
        name = next(n for n in archive.namelist() if n.endswith('/PACKAGE_MANIFEST.json'))
        manifest_data = archive.read(name)
    inputs, outputs = ROOT/'work/before', ROOT/'work/built'
    all_hosts = [p for p in sorted(inputs.glob('*.dll')) if p.name != KOREAN_DLL]
    assert len(all_hosts) == 5
    for host in all_hosts:
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp)
            root = fixture/'Steam 해군/Sea Power_Data/StreamingAssets'
            yard, ko = root/'DCM_UnitUnlock_Kotlin', root/'DCM한글패치'
            (yard/'vessels').mkdir(parents=True)
            (yard/'dcm90_registry.tsv').write_bytes(b'DCM90-ROSTER-1\n')
            ko.mkdir()
            assert select(str(root)) == yard
            a, b, manifest = yard/MOD_DLL, ko/KOREAN_DLL, ko/'PACKAGE_MANIFEST.json'
            shutil.copyfile(host,a)
            b.write_bytes(b'unrecognized build')
            manifest.write_bytes(manifest_data)
            state = fixture/'state'
            try:
                run('apply',root,state)
            except ValueError:
                assert a.read_bytes()==host.read_bytes()
            else:
                raise AssertionError('modified inputs must fail before game writes')
            shutil.copyfile(inputs/KOREAN_DLL,b)
            assert run('check',root,state)[0].startswith('추가로 적용할 파일 3')
            assert a.read_bytes()==host.read_bytes() and b.read_bytes()==(inputs/KOREAN_DLL).read_bytes()
            run('apply',root,state)
            assert a.read_bytes()==(outputs/host.name).read_bytes() and b.read_bytes()==(outputs/KOREAN_DLL).read_bytes()
            doc=json.loads(manifest.read_bytes())
            from repair import sha
            assert any(row['sha256']==sha(b) for row in doc['files'] if row.get('path')==KOREAN_DLL)
            assert run('apply',root,state)[0].endswith('0개')
            run('undo',root,state)
            assert a.read_bytes()==host.read_bytes() and b.read_bytes()==(inputs/KOREAN_DLL).read_bytes()
            assert manifest.read_bytes()==manifest_data
            # Exercise a PC already on 4.8.3, with both repaired files and the older journal.
            previous_korean=Path(sys.argv[2])
            shutil.copyfile(outputs/host.name,a)
            shutil.copyfile(previous_korean,b)
            manifest_old=json.loads(manifest_data)
            for row in manifest_old['files']:
                if row['path']==KOREAN_DLL: row.update(sha256=sha(b),size=b.stat().st_size)
            manifest_old['joint_translation']='DCM90s-4.8.3'
            original_manifest=(json.dumps(manifest_old,ensure_ascii=False,indent=2)+'\n').encode()
            manifest.write_bytes(original_manifest)
            host_timestamp=a.stat().st_mtime_ns
            assert run('check',root,state)[0].startswith('추가로 적용할 파일 2')
            run('apply',root,state)
            assert a.stat().st_mtime_ns==host_timestamp and b.read_bytes()==(outputs/KOREAN_DLL).read_bytes()
            assert run('apply',root,state)[0].endswith('0개')
            run('undo',root,state)
            assert a.stat().st_mtime_ns==host_timestamp and b.read_bytes()==previous_korean.read_bytes()
            assert manifest.read_bytes()==original_manifest
    print('PASS 5 v4.8.3 hosts: direct repair, unchanged 90s module, repeat, exact joint 4.8.3 rollback')
    print('PASS 5 v4.8.2 hosts: wrong input preserved; joint preflight, apply, repeated apply, exact DLL and manifest undo')
if __name__=='__main__':
    main()
