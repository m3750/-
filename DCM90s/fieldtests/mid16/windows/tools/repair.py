from pathlib import Path
import hashlib, json, struct, zipfile, zlib
from locale_ini import decode, patch
from locations import steam

HERE=Path(__file__).resolve().parent
V2 = "c793ada4c9330f4d6cf5a26b366e813b303f00ac2749ea245c4443e2399ae229"
FLEET472 = {
    "ebe74882c0f1cbed47fd4e14b94568891c23afca2ec2f9009057addd24c0203e",
    "b008c71be8b28d564de0f95374eb4d15c6c9c778bf1e61d15168528919f6a70c",
    "16a8c9a0a59e75a73940fe62ed7ae0e4ec312a500917a5624760f013b46bffbb",
    "cf84e06ae058c5cf5bddba5903b7b772cfaca2de8fc6e1e75efbca88dc5ec9b4",
    "f5696b34b1133974aee5de047b43193da5e11ccdc62e9b451270a029ad257021",
}

def sha(data):
    if isinstance(data, Path):
        with data.open('rb') as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    return hashlib.sha256(data).hexdigest()


def read_manifest():
    with zipfile.ZipFile(HERE/'payload.zip') as z:
        return json.loads(z.read('manifest.json'))

def registry(raw):
    text,bom,codec=decode(raw)
    lines=text.splitlines(keepends=True)
    index={}
    for i,line in enumerate(lines):
        parts=line.rstrip('\r\n').split('\t')
        if len(parts)>=10:
            index.setdefault(parts[0],[]).append((i,parts))
    return lines,index,bom,codec

def valid_png(raw):
    if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return False
    i=8
    image=False
    while i+12<=len(raw):
        size=int.from_bytes(raw[i:i+4],'big')
        end=i+8+size
        if end+4>len(raw):
            return False
        kind=raw[i+4:i+8]
        if i==8 and (kind!=b'IHDR' or size!=13 or 0 in struct.unpack('>II',raw[i+8:i+16])):
            return False
        if zlib.crc32(memoryview(raw)[i+4:end])!=int.from_bytes(raw[end:end+4],'big'):
            return False
        if kind==b'IDAT' and size:
            image=True
        if kind==b'IEND':
            return image and size==0 and end+4==len(raw)
        i=end+4
    return False

def workshops(mod):
    bases=[p for p in mod.parents if p.name.casefold()=='steamapps']
    bases.extend(r/'steamapps' for r in steam())
    return list(dict.fromkeys(p/'workshop/content/1286220' for p in bases if (p/'workshop/content/1286220').is_dir()))

def asset_sources(mod,rows,changes,notes):
    from transaction import target
    roots=workshops(mod)
    for r in rows:
        p=r['path']; dest=target(mod,p)
        if not r['sources']:
            h=sha(dest) if dest.is_file() else ''
            notes.append(f"판본 대조 · {p} · "+r['versions'].get(h,'파일 없음' if not h else '다른 판본'))
            continue
        if dest.exists():
            ok=dest.is_file() and valid_png(dest.read_bytes())
            notes.append(('PNG 확인 · ' if ok else '확인 필요 · 기존 PNG 판독 실패 · ')+p)
            continue
        candidates={}
        for supplier,filename,size in r['sources']:
            for root in roots:
                src=target(root,supplier+'/'+filename)
                if not src.is_file() or src.stat().st_size!=size:
                    continue
                raw=src.read_bytes()
                if len(raw)==size and valid_png(raw):
                    candidates[sha(raw)]=raw
        if len(candidates)==1:
            changes[p]=next(iter(candidates.values()))
            notes.append('원본 PNG 복구 가능 · '+p)
        else:
            msg='원본 없음 또는 검증 실패' if not candidates else '공급 원본 내용이 서로 다름'
            notes.append('확인 필요 · '+msg+' · '+p)

def assemble(mod):
    from transaction import target
    fleet=target(mod,'SeaPower.UnitUnlock.dll')
    if not fleet.is_file() or sha(fleet) not in FLEET472:
        raise ValueError('DCM90s v4.7.2 통합 모드 설치본을 확인해 주세요.')
    if 'workshop' in [p.casefold() for p in mod.parts]:
        raise ValueError('Sea Power 게임 폴더 안의 로컬 DCM90s를 선택하세요.')
    manifest=read_manifest()
    changes,notes,expected={},[],{}
    regfile=target(mod,'dcm90_registry.tsv')
    registry_raw=regfile.read_bytes()
    lines,index,bom,codec=registry(registry_raw)
    plugin=target(mod,'DCM90s.PlotLabel.dll')
    notes.append('버크 이름 수정 2판 · '+('설치 확인' if plugin.is_file() and sha(plugin)==V2 else '설치 지문 미확인'))
    with zipfile.ZipFile(HERE/'payload.zip') as z:
        for p,rule in manifest['files'].items():
            dest=target(mod,p)
            cur=sha(dest) if dest.is_file() else None
            if cur==rule['to']:continue
            if cur is not None and cur not in rule['from']:
                notes.append('확인 필요 · 기존 파일 보존 · '+p)
                continue
            data=z.read('sha256/'+rule['to'])
            if sha(data)!=rule['to']:raise ValueError('패치 지문 오류 · '+p)
            changes[p]=data
            expected[p]=cur
    for p,edits in manifest['language'].items():
        dest=target(mod,p)
        if not dest.is_file():
            notes.append('확인 필요 · 설치 언어표 없음 · '+p)
            continue
        raw=dest.read_bytes()
        updated,skipped,count=patch(raw,edits)
        if updated!=raw:
            changes[p]=updated
            expected[p]=sha(raw)
        notes.append(f'언어표 · {p} · 대조 키 {len(edits)} · 적용 필요 행 {count} · 보존 키 {len(skipped)}')
        notes.extend('확인 필요 · 기존 번역 보존 · '+p+' '+k for k in skipped)
    reg_changed=False
    for u,col,olds,new,p in manifest['registry']:
        active=index.get(u,[])
        if len(active)!=1:
            notes.append('확인 필요 · 등록 ID 없음 또는 중복 · '+u)
            continue
        i,parts=active[0]
        if parts[col]==new:continue
        if parts[col] not in olds:
            notes.append('확인 필요 · 기존 등록값 보존 · '+u+' 열 '+str(col+1))
            continue
        if p:
            live=target(mod,p)
            h=sha(changes[p]) if p in changes else (sha(live) if live.is_file() else None)
            if h!=new:
                notes.append('확인 필요 · 등록 지문과 파일 불일치 · '+p)
                continue
        parts[col]=new
        line=lines[i]
        lines[i]='\t'.join(parts)+line[len(line.rstrip('\r\n')):]
        reg_changed=True
    if reg_changed:
        changes['dcm90_registry.tsv']=bom+''.join(lines).encode(codec)
        expected['dcm90_registry.tsv']=sha(registry_raw)
    asset_sources(mod,manifest['pc'],changes,notes)
    # Workshop copies can only fill empty destinations.
    return changes,notes,{p:expected.get(p) for p in changes}
