import sys
import hashlib
import tempfile
from pathlib import Path
from zipfile import ZipFile
from shutil import copytree,copyfile
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'kit/tools'))
from transaction import run
from repair import sha
from export_mod import export
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);mod=root/'Steam/StreamingAssets/DCM_UnitUnlock_Kotlin'
    copytree(base/'qa/fixture',mod)
    mod.joinpath('dcm90_registry.tsv').write_text('\n'.join(s for s in (mod/'dcm90_registry.tsv').read_text().splitlines() if not s.startswith(('roc_ptg_haiou\t','sov_polnocny_c\t')))+'\n')
    copyfile(base/'work/0-489.dll',mod/'SeaPower.UnitUnlock.dll')
    ko=mod.parent/'DCM한글패치'
    with ZipFile('/mnt/data/DCM_Korean_2.2.17_HF1_Theatre_Orders.zip') as archive:archive.extractall(mod.parent)
    (mod/'openings').mkdir();(mod/'openings/example.mp4').write_bytes(b'fixture for archive preservation, not a playable video')
    def snapshot(folder):return {p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file()}
    before=snapshot(mod);lang=snapshot(ko);home=root/'backup'
    assert len(run('check',mod,home))>3 and snapshot(mod)==before
    assert len(run('apply',mod,home))>3
    assert '0개' in run('apply',mod,home)[0] and '0개' in run('check',mod,home)[0]
    assert sha(mod/'SeaPower.UnitUnlock.dll')==sha(base/'work/0-490.dll') and snapshot(ko)==lang
    full=export(mod,home,root/'share')
    with ZipFile(full) as z:
        expected={f'{mod.name}/{k}':v for k,v in snapshot(mod).items()}
        expected.update({f'{ko.name}/{k}':v for k,v in lang.items()})
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==expected
    print('ok: check, merge, repeat, full export, Korean overlay and media preserved')
    run('undo',mod,home);assert snapshot(mod)==before
    (mod/'SeaPower.UnitUnlock.dll').write_bytes(b'unsupported')
    unknown=snapshot(mod)
    try:run('apply',mod,home)
    except ValueError:pass
    else:raise AssertionError('unknown host accepted')
    assert snapshot(mod)==unknown
    print('ok: byte-exact undo and unknown host rejected without writing')
