"""Assemble the cumulative data migrations from the project's earlier release archives."""
from pathlib import Path
from zipfile import ZipFile
import shutil
import json
import hashlib

root=Path('beta001')
kit=root/'kit'
tools=kit/'tools'
original=Path('research490/kit')
shutil.copytree('release_test/DCM90s_4.8.8/runtime',kit/'runtime',dirs_exist_ok=True)
for p in original.glob('*.cmd'):
    shutil.copyfile(p,kit/p.name)
for n in ('hosts','launch.cmd','locations.py','registry.py','transaction.py','pair_assets.py','pair.json','pair.zip','pair_registry.tsv','locale_ini.py'):
    src=original/'tools'/n
    if src.is_dir():shutil.copytree(src,tools/n,dirs_exist_ok=True)
    else:shutil.copyfile(src,tools/n)
def extract(step,zip_path,component,omit=()):
    dest=tools/'steps'/step
    dest.mkdir(parents=True,exist_ok=True)
    with ZipFile(zip_path) as z:
        for info in z.infolist():
            if component not in info.filename:continue
            rel=info.filename.split(component,1)[1]
            if info.is_dir() or not rel or rel.startswith(('data/','delta/','__pycache__/')) or rel in ('start.py','launch.cmd','transaction.py','hosts.json','builds.json') or rel in omit:continue
            out=tools/rel if rel.startswith('art/') else dest/rel
            buf=z.read(info)
            if rel.startswith('art/') and out.is_file():
                assert out.read_bytes()==buf,rel
                continue
            out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(buf)
    return dest
def edit(step,name,start,end,repl=''):
    path=tools/'steps'/step/name
    s=path.read_text();a=s.index(start);b=s.index(end,a);path.write_text(s[:a]+repl+s[b:])
def sub(step,name,a,b):
    p=tools/'steps'/step/name;s=p.read_text();assert a in s,(p,a);p.write_text(s.replace(a,b))
def getver(v):return next(p for path in (root/'inputs',Path('research490/inputs')) for p in path.glob('*'+v+'*.zip'))
groups=next((root/'inputs').glob('*Groups*'))
extract('01_groups',groups,'/Groups01-16/tools/')
extract('02_groups',groups,'/Followup/')
edit('01_groups','repair.py',"    fleet=target(", "    if 'workshop'")
for step,v in [('03_world','4.8.0'),('04_china','4.8.1'),('05_names','4.8.2'),('06_ships','4.8.5'),('07_helo','4.8.6')]:
    extract(step,getver(v),'/tools/')
edit('03_world','repair.py',"    builds=load('builds.json')","    meta=load(")
sub('03_world','repair.py',"HERE/'art'/h","HERE.parents[1]/'art'/h")
edit('04_china','repair.py',"    if sha(mod/'SeaPower.UnitUnlock.dll')","    roots = libraries")
edit('05_names','repair.py',"    builds=json.loads(","    cat=json.loads")
sub('05_names','repair.py',"HERE/'art'","HERE.parents[1]/'art'")
extract('08_previews',next(Path('/mnt/data').glob('*4.8.8*.zip')),'/tools/')
sub('08_previews','profiles.py',"HERE/'art'","HERE.parents[1]/'art'") if "HERE/'art'" in (tools/'steps/08_previews/profiles.py').read_text() else None
step=tools/'steps/08_previews'
edit('08_previews','repair.py',"    dll='SeaPower.UnitUnlock.dll'","    rows,counts", "    notes=[]\n")
src=Path('three489/kit/tools')
step=tools/'steps/09_three';step.mkdir(exist_ok=True)
for n in ('repair.py','locale_ini.py','manifest.json','payload.zip'):shutil.copyfile(src/n,step/n)
edit('09_three','repair.py','def update_host(raw):','def assemble(mod):')
edit('09_three','repair.py',"    dllrel = 'SeaPower.UnitUnlock.dll'","    return changes,")
for p in (tools/'steps').rglob('*.py'):
    if p.name in ('start.py','korean.py','audit.py'):p.unlink();continue
    s=p.read_text()
    if "mod.parent" in s:
        # Shadow inputs are on the game drive. All external lookup uses the real install location.
        s=s.replace('mod.parents','original_mod().parents').replace('mod.parent','original_mod().parent')
        s=s.replace('p != mod','p != original_mod()')
        p.write_text(s+'\n\ndef original_mod():\n    import os\n    return Path(os.environ["DCM_BETA_SOURCE"])\n')
# The helicopter migration uses its standalone data path through the worker.
for n in ('repair.py','class_names.dz','class_names.json'):
    if n=='repair.py':(tools/'steps/07_helo'/n).unlink(missing_ok=True)
    else:(tools/'steps/06_ships'/n).unlink(missing_ok=True)
# Shared project-owned overlay, including the theatre-orders hotfix.
shutil.copyfile(next(Path('/mnt/data').glob('DCM_Korean_2.2.17_HF1*.zip')),tools/'korean.zip')
sub('01_groups','repair.py','from transaction import target','from core import target')
sub('02_groups','repair.py','        raw = (mod / path).read_bytes()','''        if not (mod / path).is_file():
            notes.append('언어표 없음 · '+path)
            continue
        raw = (mod / path).read_bytes()''')
for step,pattern in [('00_units','*4.7.1_UnitFix*'),('00_fleet','*4.7.2_FleetFix*')]:
    archive=next((root/'history').glob(pattern))
    dest=extract(step,archive,'/tools/',omit=('china_check.py',))
    with ZipFile(archive) as z:
        config=json.loads((dest/'manifest.json').read_bytes())
        host_blobs=set(config['dll'].values())
        for n in z.namelist():
            if '/tools/data/' not in n or Path(n).name in host_blobs:continue
            path=dest/'data'/Path(n).name;path.parent.mkdir(exist_ok=True)
            path.write_bytes(z.read(n))
    edit(step,'repair.py',"    dll=mod/","    changes={}")
    p=dest/'repair.py';s=p.read_text()
    s='\n'.join(line for line in s.split('\n') if not line.strip().startswith(('if sig in builds:','if sig in S[')))
    s=s.replace('mod.parents','original_mod().parents').replace('mod.parent','original_mod().parent')
    p.write_text(s+'\n\ndef original_mod():\n    import os\n    return Path(os.environ["DCM_BETA_SOURCE"])\n')
shutil.copyfile(root/'src/transaction_final.py',tools/'transaction.py')
