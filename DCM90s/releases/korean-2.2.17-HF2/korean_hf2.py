"""Keep the Korean files and the cumulative installer's receipt in one transaction."""
import json
from pathlib import Path
from zipfile import ZipFile
from core import sha, target

TOOLS = Path(__file__).resolve().parent

def fingerprints():
    return json.loads((TOOLS / 'korean_hf2.json').read_bytes())

def official_transition(key, previous, installed):
    files = fingerprints()
    approved = files.get(key)
    return approved is not None and previous in approved['known'] and installed in approved['known']

def read_payload():
    expected = fingerprints()
    with ZipFile(TOOLS / 'korean.zip') as archive:
        members = archive.namelist()
        if sorted(members) != sorted(expected):
            raise ValueError('한글패치 HF2 파일 목록이 다릅니다. ZIP을 다시 풀어 주세요.')
        result = {}
        for key in members:
            data = archive.read(key)
            if sha(data) != expected[key]['hf2']:
                raise ValueError('한글패치 HF2 파일 지문 오류 · ' + key)
            result[key] = data
        return result

def adopt_official_files(assets, changes, expected, recorded, changed_since):
    # A player may have manually copied the published translations. Stage even an
    # identical destination so the journal advances while retaining its first backup.
    approved = fingerprints()
    for key in changed_since:
        if key not in approved:
            continue
        path = target(assets, key)
        current = sha(path) if path.is_file() else None
        if not official_transition(key, recorded[key][1], current):
            continue
        if key not in changes:
            if current != approved[key]['hf2']:
                continue
            changes[key] = path
            expected[key] = current
        if sha(changes[key]) == approved[key]['hf2']:
            yield key
