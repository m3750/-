"""Project all data changes into a disposable shadow and validate before installing."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from zipfile import ZipFile
from core import sha, target

HERE=Path(__file__).resolve().parent
MOD='DCM_UnitUnlock_Kotlin'
KO='DCM한글패치'
HOST='SeaPower.UnitUnlock.dll'
STEPS=('01_groups','02_groups','03_world','04_china','05_names','06_ships','07_helo','08_previews','09_three','10_pair')
MARKER=MOD+'/dcm90_beta_001.json'

def link_input(src,dest):
    try:os.link(src,dest)
    except OSError:shutil.copy2(src,dest)

def external(p):
    return p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)

def mirror(mod,dest):
    for root,dirs,files in os.walk(mod):
        root=Path(root)
        rel=root.relative_to(mod)
        out=dest/rel
        out.mkdir(parents=True,exist_ok=True)
        for name in dirs+files:
            if external(root/name):raise ValueError('외부 링크를 확인하세요 · '+str(root/name))
        for name in files:
            # The data migrations never read movie files. Export reads these from the real installation.
            if not name.casefold().endswith(('.mp4','.webm','.mov','.avi')):
                link_input(root/name,out/name)

def verify_receipt(assets):
    path=assets/MARKER
    if not path.is_file():return False
    try:
        record=json.loads(path.read_bytes())
        if record.get('release')!='베타Ver.0.01' or not isinstance(record.get('files'),dict):return False
        hashes=record['files']
        if any(key not in hashes for key in (MOD+'/'+HOST,MOD+'/dcm90_registry.tsv',KO+'/SONSSAM_DCM_Korean.dll')):return False
        if hashes[MOD+'/'+HOST] not in set(json.loads((HERE/'hosts.json').read_bytes()).values()):return False
        for key,h in hashes.items():
            p=target(assets,key)
            if not p.is_file() or sha(p)!=h:return False
        return True
    except (ValueError,KeyError,TypeError):return False

def assemble(assets,scratch):
    mod=assets/MOD
    raw_host=sha(mod/HOST)
    mapping=json.loads((HERE/'hosts.json').read_bytes())
    if raw_host not in mapping:
        raise ValueError('등록되지 않은 90s DLL입니다. 현재 파일을 보존했습니다. SHA-256 '+raw_host+' · 신규 설치는 배포용 90s 전체본과 한글판을 사용하세요.')
    if verify_receipt(assets):return {},['베타Ver.0.01 · 설치 파일 지문 일치'],{}
    canonical=HERE/'hosts'/(mapping[raw_host]+'.dll')
    if sha(canonical)!=mapping[raw_host]:raise ValueError('배포 DLL 손상 · ZIP을 다시 풀어 주세요.')
    shadow=scratch/'mod'
    mirror(mod,shadow)
    originals={}
    notes=[]
    env={**os.environ,'DCM_BETA_SOURCE':str(mod),'PYTHONUTF8':'1','PYTHONIOENCODING':'utf-8'}
    report=scratch/'stage.json'
    early=json.loads((HERE/'early.json').read_bytes()).get(raw_host,[])
    for step in (*early,*STEPS):
        print('점검 중 · '+step,flush=True)
        cmd=[sys.executable,'-B','-X','utf8',str(HERE/'worker.py'),step,str(shadow),str(report)]
        result=subprocess.run(cmd,env=env,capture_output=True)
        if result.returncode:
            raise ValueError(step+' · '+result.stderr.decode('utf8',errors='replace').strip())
        touched,detail=json.loads(report.read_bytes())
        for key,old in touched.items():originals.setdefault(key,old)
        notes.extend(detail)
    reg=(shadow/'dcm90_registry.tsv').read_text('utf-8-sig').splitlines()
    for unit in ('wp_rkr_brezhnev','wp_bpk_azov','wp_rkr_lider','sov_polnocny_c','roc_ptg_haiou'):
        match=[row.split('\t') for row in reg if row.split('\t')[0]==unit]
        if len(match)!=1 or len(match[0])!=10:raise ValueError('함선 등록 누락 또는 중복 · '+unit)
        for suffix,h in zip(('.ini','_variants.ini'),match[0][8:]):
            key='vessels/'+unit+suffix
            if sha(shadow/key)!=h:raise ValueError('함선과 등록표 지문 불일치 · '+key)
    changes, expected, tracked={},{},{}
    def add(key,data,old):
        h=sha(data)
        tracked[key]=h
        if old!=h:changes[key],expected[key]=data,old
    for key,old in originals.items():add(MOD+'/'+key,shadow/key,old)
    add(MOD+'/'+HOST,canonical,raw_host)
    tracked[MOD+'/dcm90_registry.tsv']=sha(shadow/'dcm90_registry.tsv')
    # Include every authoritative resource of the five ships even when it was already installed.
    for spec in ('steps/09_three/manifest.json','pair.json'):
        for key in json.loads((HERE/spec).read_bytes())['assets']:tracked[MOD+'/'+key]=sha(target(shadow,key))
    with ZipFile(HERE/'korean.zip') as z:
        for key in z.namelist():
            if not key.startswith(KO+'/'):raise ValueError('한글 모드 폴더명 확인 필요')
            path=target(assets,key)
            add(key,z.read(key),sha(path) if path.is_file() else None)
    old_marker=assets/MARKER
    if old_marker.is_file():
        try:
            previous=json.loads(old_marker.read_bytes())
            for key,digest in previous.get('files',{}).items():
                if not key.startswith((MOD+'/',KO+'/')) or key in tracked:continue
                path=target(assets,key)
                if path.is_file() and sha(path)==digest:tracked[key]=digest
        except (ValueError,TypeError,AttributeError):pass
    record=json.dumps({'release':'베타Ver.0.01','files':tracked},sort_keys=True,ensure_ascii=False,indent=1).encode()
    changes[MARKER]=record
    expected[MARKER]=sha(old_marker) if old_marker.is_file() else None
    return changes,notes,expected
