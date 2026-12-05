import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from locale_ini import patch

HERE = Path(__file__).resolve().parent


def sha(data):
    if isinstance(data, Path):
        data = data.read_bytes()
    return hashlib.sha256(data).hexdigest()


def assemble(mod):
    changes, expected = {}, {}
    spec = json.loads((HERE / 'manifest.json').read_text('utf-8'))
    with ZipFile(HERE / 'payload.zip') as archive:
        if sorted(archive.namelist()) != sorted(spec['assets']):
            raise ValueError('패치 파일 목록이 다릅니다. ZIP을 다시 풀어 주세요.')
        for rel, hashes in spec['assets'].items():
            data = archive.read(rel)
            if sha(data) != hashes['new']:
                raise ValueError('패치 자료 손상 · ' + rel)
            dest = mod / rel
            old = sha(dest) if dest.is_file() else None
            if old == hashes['new']:
                continue
            if old is not None and old not in hashes['compatible']:
                raise ValueError('개별 수정본과 이름이 겹칩니다 · ' + rel)
            changes[rel], expected[rel] = data, old
    for rel, edits in spec['tables'].items():
        dest = mod / rel
        present = dest.is_file()
        raw = dest.read_bytes() if present else b''
        data, conflicts, count = patch(raw, edits)
        if conflicts:
            raise ValueError('기존 항목과 값이 다릅니다 · ' + rel + ' · ' + ', '.join(conflicts))
        if count:
            changes[rel] = data
            expected[rel] = sha(raw) if present else None
    notes = ['수상함 · 폴노츠니-C급 (프로젝트 773) 8척 / 하이오우급 50척',
             '두 함급을 함께 검색하려면 전체 국가와 1985년을 선택하세요.']
    return changes, notes, expected
