"""Apply the verified host delta and prefer identifiable native unit profiles."""
from functools import lru_cache
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,json,os,re,struct,zlib
from locations import steam
from locale_ini import decode,layout,patch

HERE=Path(__file__).resolve().parent
DLL='SeaPower.UnitUnlock.dll'
REPORT=[]

def sha(data):
    if isinstance(data,Path):
        with data.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    return hashlib.sha256(data).hexdigest()

def unpack_delta(src,delta):
    stream=memoryview(zlib.decompress(delta));i=4;output=bytearray()
    if stream[:4]!=b'D482':raise ValueError('패치 파일 형식 오류')
    while i<len(stream):
        code=stream[i];i+=1
        if code==67:
            offset,n=struct.unpack_from('<II',stream,i);i+=8
            if offset+n>len(src):raise ValueError('패치 참조 범위 오류')
            output.extend(src[offset:offset+n])
        elif code==76:
            n=struct.unpack_from('<I',stream,i)[0];i+=4
            if i+n>len(stream):raise ValueError('패치 데이터 누락')
            output.extend(stream[i:i+n]);i+=n
        else:raise ValueError('패치 파일 손상')
    return bytes(output)

def png(path):
    if not path.is_file() or not 45<=path.stat().st_size<=25_000_000:return False
    try:
        from PIL import Image
        with Image.open(path) as im:
            if im.format!='PNG' or max(im.size)>8192:return False
            im.verify()
        with Image.open(path) as im:return im.convert('RGBA').getchannel('A').getbbox() is not None
    except ImportError:
        try:
            with path.open('rb') as f:
                if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
                has_data=False
                while True:
                    size,tag=struct.unpack('>I4s',f.read(8));data=f.read(size)
                    if len(data)!=size or zlib.crc32(tag+data)!=struct.unpack('>I',f.read(4))[0]:return False
                    if tag==b'IHDR' and not all(0<v<=8192 for v in struct.unpack('>II',data[:8])):return False
                    if tag==b'IDAT':has_data=True
                    if tag==b'IEND':return has_data
        except (OSError,ValueError,struct.error):return False
    except (OSError,ValueError,SyntaxError):return False

def generated(path):
    if not path.is_file():return False
    try:
        from PIL import Image
        with Image.open(path) as image:
            if image.width!=640 or image.height>220:return False
            thumb=image.convert('RGBA');thumb.thumbnail((160,60))
            pixels=[(r,g,b) for r,g,b,a in thumb.getdata() if a>=245]
            return len(pixels)>30 and sum(abs(g-r-8)<=2 and abs(b-g-9)<=2 for r,g,b in pixels)/len(pixels)>.92
    except (ImportError,OSError,ValueError):return False

def libraries(mod):
    roots=[r/'steamapps/workshop/content/1286220' for r in steam()]
    for parent in mod.parents:
        if parent.name.lower()=='steamapps':roots.append(parent/'workshop/content/1286220')
    return list(dict.fromkeys(r for r in roots if r.is_dir()))

def bundled_art():
    root=HERE.parent.parent
    paths=[root/'DCM90s_v4.8.0/tools/art',root/'DCM90s_v4.8.0_WorldBalance_Playtest/DCM90s_v4.8.0/tools/art',HERE/'art']
    return [p for p in paths if p.is_dir()]

def localize(mod,live,catalog,put):
    names=json.loads(gzip.decompress((HERE/'titles.json.gz').read_bytes()))
    fixed={'Giuseppe Garibaldi':'주세페 가리발디','Bergamini':'베르가미니','Trieste':'트리에스테','Alaska class급':'알래스카급','Alaska class':'알래스카급','Nuclear-powered guided missile cruiser':'핵추진 유도탄 순양함','Reviewed campaign addition':'캠페인 추가 유닛'}
    def korean(s):
        for en,ko in fixed.items():s=s.replace(en,ko)
        return s
    count=0
    for fname in ['vessel_names.ini','aircraft_names.ini','unit_class_names.ini']:
        rel='language_ko/'+fname;f=mod/rel
        if not f.is_file():continue
        data=f.read_bytes();slots=layout(decode(data)[0])[1];edits={}
        for pair,values in slots.items():
            old=values[0][-1];new=korean(old)
            if new!=old:edits[pair]=new
        for unit in sorted(live):
            raw=catalog.get(unit,[None])[0]
            if not raw:continue
            if fname=='unit_class_names.ini':
                for key in (unit,raw):
                    title=names.get(key)
                    if title and ('displayclassnames',key) not in slots:edits[('displayclassnames',key)]=korean(title)
            elif raw!=unit and (unit,'default') in slots:
                for fld in ['default','natodefault','defaultdescription','type',*['variant'+str(n) for n in range(1,4)]]:
                    val=slots.get((unit,fld));prior=slots.get((raw,fld))
                    if not val:continue
                    candidate=korean(val[0][-1])
                    if not re.search('[가-힣]',candidate):continue
                    if prior and re.search('[가-힣]',prior[0][-1]):continue
                    # Exact raw vessel/aircraft name only. Multiple providers can use different hull lists.
                    if fld.startswith('variant') and raw not in ('rn_ddg_bristol','rn_ddg_type43','usn_cgn_alaska'):continue
                    if fld in ('default','natodefault') and names.get(raw):candidate=korean(names[raw])
                    edits.setdefault((raw,fld),candidate)
        if edits:
            new,errors,n=patch(data,[(s,k,{v[-1] for v in slots.get((s,k),[])},x) for (s,k),x in edits.items()])
            if errors:raise ValueError(errors[0])
            if new!=data:put(rel,new);count+=n
    return count

def assemble(mod):
    changes={};expected={};notes=[];REPORT.clear()
    def put(rel,data):
        path=mod/rel;old=sha(path) if path.is_file() else None
        if old!=sha(data):changes[rel]=data;expected[rel]=old
    builds=json.loads((HERE/'builds.json').read_bytes());host=mod/DLL;before=sha(host)
    if before in builds:
        upgraded=unpack_delta(host.read_bytes(),(HERE/'delta'/(before+'.dz')).read_bytes())
        if sha(upgraded)!=builds[before]:raise ValueError('복원한 DLL 지문이 배포본과 다릅니다.')
        put(DLL,upgraded)
    elif before not in builds.values():raise ValueError('v4.8.0 또는 v4.8.1 로컬 모드가 필요합니다. 현재 DLL '+before)
    cat=json.loads(gzip.decompress((HERE/'assets.json.gz').read_bytes()))
    live={r[0] for r in csv.reader((mod/'dcm90_registry.tsv').read_text('utf-8-sig').splitlines(),delimiter='\t') if len(r)==10}
    count=localize(mod,live,cat,put)
    notes.append(f'한국어 함명·설명 변경 {count}건')
    roots=libraries(mod);arts=bundled_art();valid=lru_cache(maxsize=None)(png);digest=lru_cache(maxsize=None)(sha)
    def first(paths):return next((p for p in paths if valid(p)),None)
    existing=mod/'ui/profiles';stock=mod.parent/'original/ui/profiles'
    targets=set(live)
    for folder in ['vessels','aircraft']:
        d=mod/folder
        if d.is_dir():targets.update(p.stem for p in d.glob('*.ini') if p.stem in cat)
    targets.update(cat[k][0] for k in list(targets) if k in cat)
    counts=Counter()
    for k in sorted(targets):
        if k not in cat:
            REPORT.append([k,'','등록표에만 있음','']);counts['등록표에만 있음']+=1;continue
        raw,h,providers,siblings,kind,registered=cat[k]
        dest=existing/(k+'.png');rel='ui/profiles/'+k+'.png'
        usable=valid(dest)
        original=first(root/sid/path for sid,path in providers for root in roots)
        status='제작자 원본'
        if original is None:
            original=first([stock/(raw+'.png'),stock/(k+'.png')]);status='게임 원본'
        known=usable and h and digest(dest)==h
        weak=not usable or known or generated(dest)
        if original is None and weak:
            original=first(root/sid/path for sid,path in siblings for root in roots);status='동일 함번 제작자 이미지'
        if original is None and weak:
            original=first([HERE/'captures'/(raw+'.png')]);status='사용자 게임 캡처'
        if original is None and not usable and raw!=k:
            original=first([existing/(raw+'.png')]);status='설치된 원본 ID 이미지'
        if original is None and (not usable or generated(dest)) and h:
            original=first(d/h for d in arts);status='4.8.0 보관 이미지'
            if original and digest(original)!=h:raise ValueError('보관 이미지 지문 오류 '+k)
        if original is not None:
            if not usable or digest(original)!=digest(dest):put(rel,original)
        else:status='설치 PNG 유지' if usable else '실게임 내장 그림 확인 필요'
        REPORT.append([k,raw,status,original.name if original else '']);counts[status]+=1
    notes.extend(f'{key} · {value}' for key,value in sorted(counts.items()))
    return changes,notes,expected
