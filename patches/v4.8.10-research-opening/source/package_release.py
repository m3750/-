from pathlib import Path
import json
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import os
import shutil

root=Path('research490')
deliver=root/'release'
deliver.mkdir(exist_ok=True)
patch=deliver/'DCM90s_4.8.10_Patch_KO.zip'
original=deliver/'DCM90s_4.8.10_Modified_Originals_KO.zip'
prefix='DCM90s_4.8.10'
def include(p):
    return p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'
with ZipFile(patch,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted((root/'kit').rglob('*')):
        if include(p):z.write(p,prefix+'/'+p.relative_to(root/'kit').as_posix())
with ZipFile(original,'w',ZIP_DEFLATED,compresslevel=6) as z:
    z.write(root/'src/README.md','읽어주세요.md')
    for p in sorted((root/'kit/tools/hosts').glob('*.dll')):
        z.write(p,'수정된_DLL/'+p.stem+'/SeaPower.UnitUnlock.dll')
    z.write(root/'kit/tools/hosts.json','hosts.json')
    z.write(root/'kit/tools/pair_registry.tsv','등록표_추가분.tsv')
    z.write(root/'kit/tools/pair.zip','기존_두_함선_자료.zip')
    z.write(root/'kit/tools/pair.json','기존_두_함선_한글표_및_파일목록.json')
    for p in sorted((root/'src').rglob('*')):
        if include(p):z.write(p,'source/'+p.relative_to(root/'src').as_posix())
    for p in sorted((root/'kit/tools').glob('*.py')):
        z.write(p,'installer/'+p.name)
    for n in ('Probe.cs','TextCheck.cs','install_check.py'):
        z.write(root/'qa'/n,'qa/'+n)
for file in (patch,original):
    with ZipFile(file) as z:
        assert z.testzip() is None
    target=Path('/mnt/data')/file.name
    shutil.copyfile(file,target)
    print(file.name,file.stat().st_size,hashlib.sha256(file.read_bytes()).hexdigest())
