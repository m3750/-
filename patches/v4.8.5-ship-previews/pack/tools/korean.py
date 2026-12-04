"""Apply the class-name resource delta to the verified 4.8.4 Korean overlay."""
import json
import struct
import zlib
from pathlib import Path
from repair import sha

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

def plan(root):
    here = Path(__file__).resolve().parent
    name = "SONSSAM_DCM_Korean.dll"
    preferred = root / "DCM한글패치" / name
    found = [preferred] if preferred.is_file() else list(root.glob("*/" + name))
    if len(found) != 1:
        raise ValueError("사용할 DCM 4.8.4 한글패치 폴더를 한 곳으로 확인할 수 없습니다.")
    path = found[0]
    fingerprints = json.loads((here / "class_names.json").read_bytes())
    changes, expected = {}, {}
    before = sha(path)
    data = None
    if before == fingerprints["before"]:
        data = expand(path.read_bytes(), here / "class_names.dz")
        if sha(data) != fingerprints["after"]:
            raise ValueError("한글 리소스 검증 실패")
        key = path.relative_to(root).as_posix()
        changes[key], expected[key] = data, before
    elif before != fingerprints["after"]:
        raise ValueError("먼저 4.8.4 한글 UI 패치를 적용하세요. 설치된 번역판을 보존했습니다.")
    manifest = path.with_name("PACKAGE_MANIFEST.json")
    if manifest.is_file():
        original = manifest.read_bytes()
        doc = json.loads(original.decode("utf-8-sig"))
        new_size = len(data) if data is not None else path.stat().st_size
        touched = False
        for entry in doc.get("files", []):
            if entry.get("path") == name:
                if entry.get("sha256") != fingerprints["after"] or entry.get("size") != new_size:
                    entry.update(sha256=fingerprints["after"], size=new_size)
                    touched = True
        if touched:
            key = manifest.relative_to(root).as_posix()
            changes[key] = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
            expected[key] = sha(original)
    return changes, ["함종 번역 · 미사일 순양함 / 탄도미사일 잠수함 등"], expected
