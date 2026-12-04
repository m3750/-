"""Plan a joint Korean 2.2.16 and DCM90s 4.8.2 update under StreamingAssets."""
import hashlib
import json
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_KOREAN = 'efda2bc5e16bc7d7bf6b2f3b4bc1bc90800fce716db30bf57059efa8de1239a3'
KOREAN_INPUTS = {BASE_KOREAN, 'daf4b04f4cb856cc71fa4e061efd7cd1164a4e61db12d036ab38ac59171a06fc'}
KOREAN_DLL = 'SONSSAM_DCM_Korean.dll'
MOD_DLL = 'SeaPower.UnitUnlock.dll'

def sha(data):
    if isinstance(data,Path):
        with data.open('rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    return hashlib.sha256(data).hexdigest()

def expand(source, path):
    patch = memoryview(zlib.decompress(path.read_bytes()))
    if patch[:4] != b'D482':
        raise ValueError('패치 형식을 읽을 수 없습니다.')
    data = bytearray()
    i = 4
    while i < len(patch):
        opcode = patch[i]
        i += 1
        if opcode == ord('C'):
            start, size = struct.unpack_from('<II', patch, i)
            i += 8
            if start + size > len(source):
                raise ValueError('원본 파일 범위를 벗어났습니다.')
            data.extend(source[start:start + size])
        elif opcode == ord('L'):
            size, = struct.unpack_from('<I', patch, i)
            i += 4
            if i + size > len(patch):
                raise ValueError('패치 파일이 손상됐습니다.')
            data.extend(patch[i:i + size])
            i += size
        else:
            raise ValueError('패치 명령을 읽을 수 없습니다.')
    return bytes(data)

def assemble(root):
    builds = json.loads((HERE / 'builds.json').read_bytes())
    locations = [('DCM_UnitUnlock_Kotlin', MOD_DLL)]
    normal = root / 'DCM한글패치' / KOREAN_DLL
    options = [normal] if normal.is_file() else list(root.glob('*/' + KOREAN_DLL))
    if len(options) != 1:
        raise ValueError('DCM 한글패치 2.2.16의 로컬 폴더를 한 곳으로 확인할 수 없습니다.')
    locations.append((options[0].parent.name, KOREAN_DLL))
    changes, expected, notes = {}, {}, []
    for folder, name in locations:
        path = root / folder / name
        if not path.is_file():
            raise ValueError(folder+' 설치 파일이 없습니다.')
        rel = path.relative_to(root).as_posix()
        before = sha(path)
        allowed = {k:v for k,v in builds.items() if (k in KOREAN_INPUTS) == (name == KOREAN_DLL)}
        if before in allowed:
            data = expand(path.read_bytes(), HERE/'delta'/(before+'.dz'))
            if sha(data) != allowed[before]:
                raise ValueError(folder+' 출력 파일 검증 실패')
            changes[rel], expected[rel] = data, before
            after = allowed[before]
            notes.append(folder+' · 적용 가능')
        elif before in allowed.values():
            after = before
            notes.append(folder+' · 공동 번역 적용됨')
        else:
            raise ValueError(folder+' 버전을 확인하세요. DCM 한글패치 2.2.16 또는 공동 번역 4.8.3과 DCM90s 4.8.2 또는 4.8.3이 필요합니다.')
        if name == KOREAN_DLL:
            manifest = path.with_name('PACKAGE_MANIFEST.json')
            if manifest.is_file():
                current = manifest.read_bytes()
                doc = json.loads(current.decode('utf-8-sig'))
                for row in doc.get('files', []):
                    if row.get('path') == name:
                        row.update(sha256=after, size=len(changes[rel]) if rel in changes else path.stat().st_size)
                doc['joint_translation'] = 'DCM90s-4.8.4'
                updated = (json.dumps(doc,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
                if updated != current:
                    key=manifest.relative_to(root).as_posix()
                    changes[key],expected[key]=updated,sha(current)
    return changes, notes, expected
