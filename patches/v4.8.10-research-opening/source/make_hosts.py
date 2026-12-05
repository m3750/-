"""Match every 4.8.9 build derived from a published 4.8.8 host to its own preset."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile
root=Path('research490')
kits=root/'inputs'
work=root/'work'
sys.path.insert(0,str(Path('release_test/DCM90s_4.8.8/tools').resolve()))
from delta import expand
def sha(data):return hashlib.sha256(data).hexdigest()
def updated(data,archive):
    old=sha(data)
    with ZipFile(archive) as z:
        name=next(n for n in z.namelist() if n.endswith('/'+old+'.dz'))
        patch=work/'tmp.dz'
        patch.write_bytes(z.read(name))
        result=expand(data,patch)
        ref=next(n for n in z.namelist() if n.endswith('/tools/hosts.json') or n.endswith('/tools/builds.json') and '/tools/hosts.json' not in '\n'.join(z.namelist()))
        assert sha(result)==json.loads(z.read(ref))[old]
        return result
latest=next(Path('/mnt/data').glob('*4.8.8*.zip'))
mapping={}
with ZipFile(next(kits.glob('*4.8.0*'))) as base:
    for cap,name in enumerate(n for n in base.namelist() if '/tools/data/' in n):
        data=base.read(name)
        target=(work/f'{cap}-490.dll').read_bytes()
        key=sha(target)
        (root/'kit/tools/hosts'/(key+'.dll')).write_bytes(target)
        for version in ('4.8.0','4.8.2','4.8.4','4.8.6'):
            if version!='4.8.0':data=updated(data,next(kits.glob('*'+version+'*')))
            previous=updated(data,latest)
            src=work/'map-src.dll';dest=work/'map-target.dll'
            src.write_bytes(previous)
            subprocess.run(['/tmp/air489/mono','three489/kit/tools/ExtendRoster.exe',str(src),str(dest),'three489/kit/tools/wide.tsv'],check=True)
            old=sha(dest.read_bytes())
            assert old not in mapping
            mapping[old]=key
            if version=='4.8.6':assert old==sha((work/f'{cap}-489.dll').read_bytes())
assert len(mapping)==20 and len(set(mapping.values()))==5
(root/'kit/tools/hosts.json').write_text(json.dumps(mapping,indent=2)+'\n')
