"""Test the Windows installer's Python entry point with actual release bytes."""
from pathlib import Path
import hashlib,os,sys,subprocess,shutil,json,tempfile
from zipfile import ZipFile
base=Path(__file__).resolve().parents[1]
tools=base/'kit/tools'
reported='1872d1c3011c9495350c6d09195a002f94cc220bf8f351a5e14e039ef8cc6f31'
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def fingerprint(path):return {f.relative_to(path).as_posix():h(f) for f in path.rglob('*') if f.is_file()}
def exercise(name,source,host):
    parent=base/'work'/name
    if parent.exists():shutil.rmtree(parent)
    assets=parent/'Sea Power_Data/StreamingAssets'
    mod=assets/'DCM_UnitUnlock_Kotlin';shutil.copytree(source,mod)
    shutil.copyfile(host,mod/'SeaPower.UnitUnlock.dll')
    if name=='reported':
        for key in ('wp_rkr_brezhnev','wp_bpk_azov','wp_rkr_lider','sov_polnocny_c','roc_ptg_haiou'):
            for p in (mod/'vessels').glob(key+'*.ini'):p.unlink()
        p=mod/'dcm90_registry.tsv'
        p.write_text('\n'.join(line for line in p.read_text().splitlines() if line.split('\t')[0] not in ('wp_rkr_brezhnev','wp_bpk_azov','wp_rkr_lider','sov_polnocny_c','roc_ptg_haiou'))+'\n')
        assert h(mod/'SeaPower.UnitUnlock.dll')==reported
    ko=assets/'DCM한글패치';ko.mkdir()
    (ko/'SONSSAM_DCM_Korean.dll').write_bytes(b'fixture older translation')
    (mod/'fixture.mp4').write_bytes(b'Media preservation test')
    before=fingerprint(assets)
    env={**os.environ,'LOCALAPPDATA':str(parent/'user')}
    def run(action):
        c=subprocess.run([sys.executable,'-B',str(tools/'start.py'),action,str(mod)],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if c.returncode:raise RuntimeError(c.stdout)
        return c.stdout
    run('apply')
    marker=json.loads((mod/'dcm90_beta_001.json').read_bytes())
    assert len(marker['files'])>30
    for path,digest in marker['files'].items():assert h(assets/path)==digest
    for s in ('wp_rkr_brezhnev','wp_bpk_azov','wp_rkr_lider','sov_polnocny_c','roc_ptg_haiou'):
        assert sum(row.startswith(s+'\t') for row in (mod/'dcm90_registry.tsv').read_text('utf-8-sig').splitlines())==1
    assert '0개' in run('check') and '0개' in run('apply')
    sys.path.insert(0,str(tools))
    from export_mod import export
    out=export(assets,parent/'export-lock',parent/'output')
    for folder,label in ((mod,'DCM90s_전체본'),(ko,'DCM_한글패치')):
        with ZipFile(out/(label+'_베타Ver.0.01.zip')) as z:
            expect=fingerprint(folder)
            assert len(z.namelist())==len(expect)
            for n in z.namelist():assert hashlib.sha256(z.read(n)).hexdigest()==expect[n.split('/',1)[1]]
    run('undo')
    assert fingerprint(assets)==before
    print(name,'passed / tracked',len(marker['files']),'initial files',len(before),flush=True)
if __name__=='__main__':
    src=Path('research490/qa/fixture')
    exercise('reported',src,base/'work/reported.dll')
    with ZipFile(next(Path('research490/inputs').glob('*4.7.2*'))) as z:
        n=next(n for n in z.namelist() if '/tools/data/' in n)
        path=base/'work/oldest-test.dll';path.write_bytes(z.read(n))
    if len(sys.argv)>1:exercise('old',Path(sys.argv[1]),path)
    if len(sys.argv)>1:exercise('release470',Path(sys.argv[1]),base/'work/official470.dll')
