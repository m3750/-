"""Update the verified Korean overlay under its own local mod directory."""
import hashlib
import json
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DLL = "SONSSAM_DCM_Korean.dll"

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


def language(root):
    path = root / DLL
    if not path.is_file():
        raise ValueError("한글패치 DLL을 찾을 수 없습니다.")
    builds = json.loads((HERE / "builds.json").read_bytes())
    original = path.read_bytes()
    before = sha(original)
    after = builds["output"]
    changes, expected = {}, {}
    size = len(original)
    if before != after:
        if before not in builds["inputs"]:
            raise ValueError("한글패치 버전을 확인하세요. 원본 2.2.16, 공동 번역 4.8.4 또는 4.8.5가 필요합니다.")
        updated = expand(original, HERE / "delta" / (before + ".dz"))
        if sha(updated) != after:
            raise ValueError("한글패치 출력 검증에 실패했습니다.")
        changes[DLL], expected[DLL], size = updated, before, len(updated)
    manifest = path.with_name("PACKAGE_MANIFEST.json")
    if manifest.is_file():
        raw = manifest.read_bytes()
        doc = json.loads(raw.decode("utf-8-sig"))
        touched = doc.get("joint_translation") != "DCM90s-4.8.6"
        doc["joint_translation"] = "DCM90s-4.8.6"
        for entry in doc.get("files", []):
            if entry.get("path") == DLL and (entry.get("sha256"), entry.get("size")) != (after, size):
                entry.update(sha256=after, size=size)
                touched = True
        if touched:
            changes[manifest.name] = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
            expected[manifest.name] = sha(raw)
    return changes, ["캠페인 메시지 · 해군 전문 · 시간 경과 보고 · 전투 알림 한글 4.8.6"], expected

def combined(assets, language_dir):
    from helicopter import plan
    changes, notes, expected = language(language_dir)
    changes = {language_dir.name + "/" + k: v for k, v in changes.items()}
    expected = {language_dir.name + "/" + k: v for k, v in expected.items()}
    mod = assets / "DCM_UnitUnlock_Kotlin"
    if not mod.is_dir():
        return changes, notes, expected
    host = mod / "SeaPower.UnitUnlock.dll"
    if not host.is_file():
        raise ValueError("90s 로컬 모드의 SeaPower.UnitUnlock.dll을 찾을 수 없습니다.")
    def put(path, data):
        before = sha(path) if path.is_file() else None
        if before != sha(data):
            key = path.relative_to(assets).as_posix()
            changes[key], expected[key] = data, before
    builds = json.loads((HERE/"hosts.json").read_bytes())
    raw = host.read_bytes()
    before = sha(raw)
    if before in builds:
        data = expand(raw, HERE/"delta"/(before+".dz"))
        if sha(data) != builds[before]:
            raise ValueError("연구 이동 모듈 검증에 실패했습니다.")
        put(host, data)
    elif before not in builds.values():
        raise ValueError("DCM90s 4.8.4 이상을 먼저 적용하세요. 기존 모드 파일을 보존했습니다.")
    notes.extend(plan(mod, put))
    notes.append("DCM90s · 함장 모드의 연구기관 이동 및 SH-3J 항공대")
    return changes, notes, expected
