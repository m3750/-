"""Compare two supported upgrade routes using the actual installer's apply/check/undo/export entry point."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

MOD = 'DCM_UnitUnlock_Kotlin'
KO = 'DCM한글패치'
PLUGIN = 'DCM90s.BattleResultFix.dll'


def fingerprint(root):
    result = {}
    for path in root.rglob('*'):
        if path.is_file():
            with path.open('rb') as f:
                result[path.relative_to(root).as_posix()] = hashlib.file_digest(f, 'sha256').hexdigest()
    return result


def main(prebeta, legacy_zip, cumulative_zip, working):
    with TemporaryDirectory(dir=working) as tmp:
        tmp = Path(tmp)
        kits={}
        for release, archive in [('01', legacy_zip), ('02', cumulative_zip)]:
            with ZipFile(archive) as z: z.extractall(tmp / 'kits')
            kits[release]=tmp / 'kits'/('DCM90s_Beta_0.'+release)
        def exercise(route):
            home=tmp / route / 'userdata'
            assets=tmp / route / '한글 경로/Sea Power_Data/StreamingAssets'
            mod=assets / MOD
            shutil.copytree(prebeta,mod)
            (assets/KO).mkdir()
            (assets/KO/'기존_이용자_메모.txt').write_text('preserve',encoding='utf-8')
            if route=='upgraded':
                # Reference path: a consistent pre-beta intake index accepted by the unmodified 0.01 installer.
                # Direct 0.02 installation retains and exercises the stale rows from the v4.7.0 fixture.
                for name in ['dcm90_intake/candidates.tsv','dcm90_intake/files.tsv']:
                    table=mod/name
                    old=b'970a302f687ba759c7cb798bde3916c387546dd60578e2fe7fca75df8b83f256'
                    good=b'2a9af57a1ebfb1d2a40231747f5595cdce714f49202f4bd5440891ed3472095b'
                    data=table.read_bytes()
                    rows=[row.replace(old,good) if row.startswith(b'd9_plan_type_051c_ce75ae_e\t') else row for row in data.splitlines(True)]
                    table.write_bytes(b''.join(rows))
            before=fingerprint(assets)
            assert MOD+'/dcm90_beta_001.json' not in before and MOD+'/'+PLUGIN not in before
            def run(ver, action):
                proc=subprocess.run([sys.executable,'-B','-X','utf8',str(kits[ver]/'tools/start.py'),action,str(mod)],
                    env={**os.environ,'LOCALAPPDATA':str(home),'PYTHONIOENCODING':'utf-8','PYTHONHASHSEED':'37'},capture_output=True,text=True)
                if proc.returncode: raise RuntimeError(proc.stdout+proc.stderr)
                return proc.stdout
            if route=='upgraded':
                run('01','apply')
                assert (mod/'dcm90_beta_001.json').is_file() and not (mod/PLUGIN).exists()
            report=run('02','apply')
            print(route,report.strip().splitlines()[-2:],flush=True)
            assert '추가로 적용할 파일 0개' in run('02','check')
            assert '변경할 파일 0개' in run('02','apply')
            after=fingerprint(assets)
            assert after[MOD+'/'+PLUGIN]=='7f40de15020fe88182277d40fe155675ebbd837c279add2767a71cd2361d0685'
            assert KO+'/SONSSAM_DCM_Korean.dll' in after
            if route=='direct':
                run('02','export')
                out=next((kits['02']/'공유용').iterdir())
                for folder,title in [(MOD,'DCM90s_전체본'),(KO,'DCM_한글패치')]:
                    with ZipFile(out/(title+'_베타Ver.0.02.zip')) as exported:
                        expected={k:v for k,v in after.items() if k.startswith(folder+'/')}
                        assert set(exported.namelist())==set(expected)
                        for path,h in expected.items():
                            with exported.open(path) as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h
                print('Both exported mod archives match installed bytes.',flush=True)
            run('02','undo')
            assert before==fingerprint(assets)
            print(route,'reinstall, check, undo verified',len(after),'final files',flush=True)
            return after
        with ThreadPoolExecutor(max_workers=2) as pool:
            direct,updated=pool.map(exercise,('direct','upgraded'))
        differences=[k for k in sorted(direct.keys()|updated.keys()) if direct.get(k)!=updated.get(k)]
        assert not differences, differences
        print('PASS: pre-beta -> 0.02 and pre-beta -> 0.01 -> 0.02 produce identical files and hashes.',flush=True)

if __name__=='__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
