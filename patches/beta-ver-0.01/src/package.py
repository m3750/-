from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil
root=Path('beta001')
release=Path('/mnt/data')
kit=root/'kit'
def valid(p):return p.is_file() and not {'__pycache__','.git'}&set(p.parts) and p.suffix!='.pyc'
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
patch=release/'DCM90s_베타Ver.0.01_누적패치.zip'
ko=release/'DCM_한글패치_베타Ver.0.01.zip'
originals=release/'DCM90s_베타Ver.0.01_수정원본.zip'
shutil.copyfile(kit/'tools/korean.zip',ko)
with ZipFile(patch,'w',ZIP_DEFLATED,compresslevel=5) as z:
    for p in sorted(kit.rglob('*')):
        if valid(p):z.write(p,'DCM90s_Beta_0.01/'+p.relative_to(kit).as_posix())
with ZipFile(originals,'w',ZIP_DEFLATED,compresslevel=5) as z:
    z.write(root/'원본안내.txt','원본안내.txt')
    for p in sorted((kit/'tools/hosts').glob('*.dll')):
        z.write(p,'수정된_DLL/'+p.stem+'/SeaPower.UnitUnlock.dll')
    for p in (kit/'tools/early.json',kit/'tools/hosts.json',kit/'tools/pair_registry.tsv'):
        z.write(p,'자료/'+p.name)
    for p in sorted(Path('research490/src').rglob('*')):
        if valid(p):z.write(p,'research490/src/'+p.relative_to('research490/src').as_posix())
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if not valid(p) or not (rel.parts[0] in ('qa','src') or rel.parts[0:2]==('kit','tools') and p.suffix=='.py' and p.name!='png.py'):continue
        z.write(p,'beta001/'+rel.as_posix())
    z.write(root/'work/inputs.json','이전_배포본_SHA256.json')
    z.write(root/'work/research-verification.txt','검수/오프닝.txt')
for p in (patch,ko,originals):
    with ZipFile(p) as z:assert not z.testzip()
    print(p.name,p.stat().st_size,digest(p),flush=True)
