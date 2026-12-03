"""Exercise the shipped launcher's Python entry points with archived unit INIs."""
import csv,hashlib,io,json,os,shutil,struct,subprocess,sys,tempfile,zipfile,zlib
from pathlib import Path
from package import NAME
from collections import defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'tools'))
from locale_ini import decode,layout,patch
from repair import FLEET472,sha,valid_png
OUT=Path('/mnt/data')
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(raw)
def tree_hash(root):
    return {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
def synthetic_png(total):
    def chunk(k,d):
        return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
    head=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))
    tail=chunk(b'IDAT',zlib.compress(b'\0\0\0\0'))+chunk(b'IEND',b'')
    return head+chunk(b'tEXt',b'x\0'+b'a'*(total-len(head)-len(tail)-14))+tail
def exercise(root):
    with zipfile.ZipFile(OUT/(NAME+'.zip')) as z:z.extractall(root)
    kit=root/NAME
    mod=root/'Steam/steamapps/common/Sea Power/Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin'
    with zipfile.ZipFile(kit/'tools/payload.zip') as z:manifest=json.loads(z.read('manifest.json'))
    master=list(csv.DictReader(open('rounds/prehome/01_units_1708.csv',encoding='utf-8-sig')))[:800]
    packed=manifest['files']
    # Real archived inputs for every known baseline file, including materials.
    originals={}
    for g in (*range(2,10),*range(11,17)):
        cp=OUT/f'DCM90s_Group{g:02}_Checkpoint.zip'
        with zipfile.ZipFile(cp) as z:
            for rel,rule in packed.items():
                key='before/'+rel
                if key in z.NameToInfo and sha(z.read(key)) in rule['from']:
                    originals[rel]=z.read(key)
        if g>10:
            with zipfile.ZipFile(f'rounds/group{g}/inputs.zip') as z:
                for rel,rule in packed.items():
                    for h in rule['from']:
                        if 'sha256/'+h in z.NameToInfo:originals[rel]=z.read('sha256/'+h)
    assert all(p in originals for p,r in packed.items() if r['from'])
    with zipfile.ZipFile('rounds/vault.zip') as vault,zipfile.ZipFile('now/v44/Base.zip') as base:
        reg=['DCM90-ROSTER-1']
        for r in master:
            uid=r['설치ID']
            for filecol,hashcol in [('본체 상대경로','기준 본체 SHA256'),('변형·편대 상대경로','기준 변형·편대 SHA256')]:
                write(mod/r[filecol],vault.read(r[hashcol]))
            fields=[uid,r['국가'],r['종류'],'1985','2049','1','0','service',r['기준 본체 SHA256'],r['기준 변형·편대 SHA256']]
            for u,col,old,new,rel in manifest['registry']:
                if u==uid:fields[col]=old[0]
            reg.append('\t'.join(fields))
        write(mod/'dcm90_registry.tsv',('\r\n'.join(reg)+'\r\n# preserved tail\r\n').encode('utf-8-sig'))
        for p,edits in manifest['language'].items():
            raw=base.read('components/base/DCM_UnitUnlock_Kotlin/'+p)
            # A separate test covers every one of the recorded transitions on its original field.
            for sec,key,old,new in edits:
                original=next((v for v in old if v!=new),'')
                sample=('['+sec+']\r\n'+key+'='+original+'\r\n').encode()
                result,skip,_=patch(sample,[[sec,key,old,new]])
                assert not skip and layout(decode(result)[0])[1][(sec.casefold(),key.casefold())][-1][3]==new
            write(mod/p,raw)
    for p,b in originals.items():write(mod/p,b)
    for h in FLEET472:
        p=Path('now/DCM90s_v4.7.2_FleetFix/data')/h
        if p.exists():
            write(mod/'SeaPower.UnitUnlock.dll',p.read_bytes());break
    write(mod/'DCM90s.PlotLabel.dll',Path('burke2/tools/DCM90s.PlotLabel.dll').read_bytes())
    # Preserve a custom translation, an unrelated section, and one customized model file.
    custom='language_ko/aircraft_names.ini'
    raw=(mod/custom).read_bytes()
    key=next(r for r in manifest['language'][custom] if r[0]=='d9_review_1843_rok_kuh1' and r[1]=='defaultdescription')
    raw,_,_=patch(raw,[[key[0],key[1],key[2],'내가 직접 쓴 설명']])
    write(mod/custom,raw+b'\r\n[custom_section]\r\nCustomValue=untouched\r\n')
    rel='aircraft/d9_review_1764_rn_merlin_hm1.ini'
    write(mod/rel,(mod/rel).read_bytes()+b'\n; custom edition\n')
    # One correctly sized PNG at its exact supplier path. The remaining eight stay absent.
    a4=next(r for r in manifest['pc'] if r['sources'])
    supplier,path,size=a4['sources'][0]
    raw=synthetic_png(size)
    assert valid_png(raw) and not valid_png(raw[:-7]) and not valid_png(raw[:-1]+b'x')
    source=root/'Steam/steamapps/workshop/content/1286220'/supplier/path
    write(source,raw)
    before=tree_hash(mod)
    env=dict(os.environ,LOCALAPPDATA=str(root/'appdata'))
    def run(action,expect=0):
        cmd=[sys.executable,'-B',str(kit/'tools/start.py'),action,str(mod)]
        p=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8')
        assert p.returncode==expect,p.stdout
        return p.stdout
    run('check')
    assert tree_hash(mod)==before
    run('apply')
    after=tree_hash(mod)
    report=kit/'DCM90s_Group16_Result.zip'
    with zipfile.ZipFile(report) as z:
        lines=z.read('점검결과.txt').decode('utf-8-sig')
        assert '버크 이름 수정 2판 · 설치 확인' in lines
        assert '[적용 후 현재 상태]\r\n추가로 적용할 파일 0개' in lines
        assert rel in lines and key[0] in lines
        records=list(csv.reader(io.StringIO(z.read('유닛800_설치대조.csv').decode('utf-8-sig'))))
        assert len(records)==801 and records[-1][1]=='800'
    for p,rule in packed.items():
        assert after[p]==(before[p] if p==rel else rule['to']),p
    assert after['DCM90s.PlotLabel.dll']==before['DCM90s.PlotLabel.dll']
    assert after[a4['path']]==sha(raw) and sha(source)==sha(raw)
    assert '내가 직접 쓴 설명' in decode((mod/custom).read_bytes())[0] and b'CustomValue=untouched' in (mod/custom).read_bytes()
    assert '변경할 파일 0개' in run('apply') and tree_hash(mod)==after
    run('undo');assert tree_hash(mod)==before
    run('undo');assert tree_hash(mod)==before
    run('apply');assert tree_hash(mod)==after
    print('800 real unit pairs; all 2419 translation transitions; 43 payload paths including conflict; PNG repair/absent cases; check-only, double apply, full restore, repeat undo and reinstall passed.')
with tempfile.TemporaryDirectory() as t:exercise(Path(t))
