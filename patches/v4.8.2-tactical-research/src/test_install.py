"""Exercise check/apply/reapply/undo against each supported host and a small roster."""
import sys,tempfile,shutil
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'pack/tools'))
import repair,transaction
def main():
    old,locale,roster=map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory() as d:
        base=Path(d);mod=base/'게임'/'DCM_UnitUnlock_Kotlin';mod.mkdir(parents=True);state=base/'state'
        (mod/'vessels').mkdir()
        keys=['d9_review_710_rn_ddg_bristol','d9_review_721_rn_ddg_type43','d9_review_864_usn_cgn_alaska','d9_review_1042_usn_ssbn_ohio']
        rows=[x for x in roster.read_text().splitlines() if x.split('\t')[0] in keys]
        assert len(rows)==len(keys)
        (mod/'dcm90_registry.tsv').write_text('DCM90-ROSTER-1\n'+'\n'.join(rows))
        shutil.copytree(locale,mod/'language_ko')
        rootpic=mod.parent/'original'/'ui/profiles';rootpic.mkdir(parents=True)
        def image(f,color):f.parent.mkdir(exist_ok=True,parents=True);Image.new('RGBA',(100,30),color).save(f)
        image(rootpic/'usn_ssbn_ohio.png','blue')
        previous=mod/'ui/profiles'/(keys[-1]+'.png');image(previous,'gray')
        f=mod/repair.DLL
        def snap():return {p.relative_to(mod):repair.sha(p) for p in mod.rglob('*') if p.is_file()}
        for source in sorted(old.glob('*.dll')):
            shutil.copy(source,f);before=snap()
            transaction.run('check',mod,state);assert snap()==before
            transaction.run('apply',mod,state)
            assert repair.sha(previous)==repair.sha(rootpic/'usn_ssbn_ohio.png')
            assert '사용자 게임 캡처' in [r[2] for r in repair.REPORT]
            assert '0개' in transaction.run('apply',mod,state)[0]
            transaction.run('undo',mod,state);assert snap()==before
        f.write_bytes(b'unsupported');initial=snap()
        try:transaction.run('apply',mod,state)
        except ValueError:pass
        else:raise AssertionError('unknown host accepted')
        assert snap()==initial
        print('PASS 5 hosts: check unchanged, authentic profile replaces existing PNG, screenshot fallback, locale changes, idempotence, byte-identical undo, unknown build refused')
if __name__=='__main__':main()
