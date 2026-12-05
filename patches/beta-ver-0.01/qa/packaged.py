import json,hashlib,sys,tempfile,subprocess,os,shutil
from pathlib import Path
from zipfile import ZipFile
root=Path('beta001').resolve()
src=root.parent/'research490/qa/fixture'
qa=root/'work/zip-test'
qa.mkdir(exist_ok=True)
with ZipFile('/mnt/data/DCM90s_베타Ver.0.01_누적패치.zip') as z:
    z.extractall(qa)
kit=qa/'DCM90s_Beta_0.01'
sys.path.insert(0,str(kit/'tools'))
from core import sha
from transaction import run
from repair import verify_receipt
with tempfile.TemporaryDirectory(dir=qa) as tmp:
    base=Path(tmp)
    assets=base/'기존 한글 경로/Sea Power_Data/StreamingAssets'
    mod=assets/'DCM_UnitUnlock_Kotlin'
    shutil.copytree(src,mod)
    shutil.copyfile(root/'work/reported.dll',mod/'SeaPower.UnitUnlock.dll')
    t=next(x for x in (kit/'tools/steps/09_three').glob('payload.zip'))
    with ZipFile(t) as z:z.extractall(mod)
    oldhash=sha(mod/'SeaPower.UnitUnlock.dll')
    lang=root/'kit/tools/korean.zip'
    with ZipFile(lang) as z:z.extractall(assets)
    orig={p.relative_to(assets).as_posix():sha(p) for p in assets.rglob('*') if p.is_file()}
    home=base/'복원'
    pending=run('check',assets,home)
    assert len(pending)>1 and sha(mod/'SeaPower.UnitUnlock.dll')==oldhash
    assert orig=={p.relative_to(assets).as_posix():sha(p) for p in assets.rglob('*') if p.is_file()}
    run('apply',assets,home)
    assert verify_receipt(assets)
    assert sha(mod/'SeaPower.UnitUnlock.dll')=='d6e0aa750987ff23a2599ca7e3b1e2acd2d55966be37706e80036d7a8052ea9b'
    assert '0개' in run('check',assets,home)[0]
    run('undo',assets,home)
    assert orig=={p.relative_to(assets).as_posix():sha(p) for p in assets.rglob('*') if p.is_file()}
    print('PASS: extracted distribution, reported DLL + prior three ships, Korean path, preflight, apply, second check, undo.')
