"""Exercise the existing install / check / undo / export paths on disposable receipts."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = 'DCM90s_Beta_0.03/'
MOD = 'DCM_UnitUnlock_Kotlin'
KO = 'DCM한글패치'
MARKER = MOD+'/dcm90_beta_001.json'
HOST = MOD+'/SeaPower.UnitUnlock.dll'

def extract_tools(pack, dest):
    with ZipFile(pack) as z:
        for name in z.namelist():
            if name.startswith(ROOT+'tools/'):
                z.extract(name,dest)
    return dest/ROOT/'tools'

def fingerprint(data):
    return hashlib.sha256(data).hexdigest()

def run(tools, snippet, assets, home, *extra):
    paths = list(map(str,(tools,assets,home,*extra)))
    setup = ('import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);'
             'assets,home=map(Path,sys.argv[2:4]);import repair;from transaction import run;')
    out = subprocess.run([sys.executable,'-B','-c',setup+snippet,*paths],capture_output=True,text=True)
    if out.returncode:
        raise RuntimeError(out.stderr+out.stdout)
    return out.stdout.strip()

def make_fixture(tools,assets,version):
    def put(key,data):
        dest=assets/key
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        files[key]=fingerprint(data)
    files={}
    host=next(iter(json.loads((tools/'beta03/host-map.json').read_bytes())))
    put(HOST,(tools/'hosts'/(host+'.dll')).read_bytes())
    put(MOD+'/dcm90_registry.tsv',b'DCM90-ROSTER-1\n')
    with ZipFile(tools/'korean.zip') as z:
        for name in z.namelist(): put(name,z.read(name))
    if version >= 2:
        name='DCM90s.BattleResultFix.dll'
        (assets/MOD/name).write_bytes((tools/name).read_bytes())
    (assets/MARKER).write_text(json.dumps({'release':'베타Ver.0.01','files':files},ensure_ascii=False))

def tree(path):
    return {p.relative_to(path).as_posix():fingerprint(p.read_bytes()) for p in path.rglob('*') if p.is_file()}

def main(first, second, drop, muse):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        orig=extract_tools(first,base/'old')
        new=extract_tools(second,base/'new')
        export="from export_mod import export;print(export(assets,home,Path(sys.argv[4])))"
        for case in ('0.01','0.02','0.03','raw-muse','manual-hf2','unknown-change'):
            root=base/case
            assets=root/'StreamingAssets'
            home=root/'backup'
            make_fixture(orig,assets,int(case[-1]) if case in ('0.01','0.02') else 2)
            before=tree(assets)
            if case not in ('0.01','0.02'):
                run(orig,"print(run('apply',assets,home)[0])",assets,home)
                assert run(orig,"print(repair.verify_receipt(assets))",assets,home)=='True'
                # Reproduce installations where the original cumulative installer also
                # wrote the Korean files: keep backups for their pre-install contents.
                state=json.loads((home/'state.json').read_bytes())
                for path,h in before.items():
                    if path.startswith(KO+'/'):
                        data=(assets/path).read_bytes()
                        (home/'objects'/h).write_bytes(data)
                        state['files'][path]=[h,h]
                (home/'state.json').write_text(json.dumps(state))
            if case=='raw-muse':
                for p in muse.iterdir():
                    if p.name!='APPLIED.md': shutil.copyfile(p,assets/KO/p.name)
            if case=='manual-hf2':
                with ZipFile(drop) as z: z.extractall(assets)
            if case=='unknown-change':
                p=assets/KO/'_info.ini'
                p.write_text('personal edit',encoding='utf8')
                changed=tree(assets)
                error=run(new,"\ntry:run('apply',assets,home)\nexcept (ValueError,RuntimeError) as e:print(e)",assets,home)
                assert error and tree(assets)==changed
                print(case,'preserved')
                continue
            print(case,run(new,"print(run('apply',assets,home)[0])",assets,home))
            assert run(new,"print(repair.verify_receipt(assets))",assets,home)=='True'
            assert run(orig,"print(repair.verify_receipt(assets))",assets,home)=='True'
            assert '추가로 적용할 파일 0개' in run(new,"print(run('check',assets,home)[0])",assets,home)
            assert '변경할 파일 0개' in run(new,"print(run('apply',assets,home)[0])",assets,home)
            if case in ('0.03','raw-muse'):
                directory=Path(run(new,export,assets,home,root/'exports'))
                exported=next(directory.glob('DCM_한글패치*.zip'))
                with ZipFile(exported) as e,ZipFile(drop) as d:
                    assert sorted(e.namelist())==sorted(d.namelist())
                    assert all(e.read(k)==d.read(k) for k in d.namelist())
            run(new,"print(run('undo',assets,home)[0])",assets,home)
            assert tree(assets)==before,case+' restore'
            print(case,'check / reinstall / restore OK')
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
