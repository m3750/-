import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

from locale_ini import patch

HERE = Path(__file__).resolve().parent


def sha(value):
    return hashlib.sha256(value.read_bytes() if isinstance(value, Path) else value).hexdigest()


def registry_bytes(raw, additions):
    text = raw.decode('utf-8-sig')
    if text.splitlines()[:1] != ['DCM90-ROSTER-1']:
        raise ValueError('지원하는 DCM90s 함선 등록표를 찾을 수 없습니다.')
    lines = text.splitlines()
    by_id = {}
    for line in lines[1:]:
        by_id.setdefault(line.split('\t')[0].casefold(), []).append(line)
    extra = []
    for cells in additions:
        row = '\t'.join(cells)
        existing = by_id.get(cells[0].casefold(), [])
        if existing and existing != [row]:
            raise ValueError('기존 등록과 충돌 · '+cells[0])
        if not existing:
            extra.append(row)
    if not extra:
        return raw
    nl = '\r\n' if '\r\n' in text else '\n'
    return raw + (('' if text.endswith(('\r','\n')) else nl) + nl.join(extra) + nl).encode('utf-8')


def update_host(raw):
    with tempfile.TemporaryDirectory(prefix='dcm-three-ships-') as tmp:
        temp = Path(tmp)
        src, out = temp/'original.dll', temp/'extended.dll'
        src.write_bytes(raw)
        command = [str(HERE/'ExtendRoster.exe'), str(src), str(out), str(HERE/'wide.tsv')]
        if os.name != 'nt':
            command.insert(0,'mono')
        proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            raise ValueError('DCM90s 캠페인 모듈을 검사하지 못했습니다. '+proc.stdout.decode(errors='replace').strip())
        return out.read_bytes()


def assemble(mod):
    spec = json.loads((HERE/'manifest.json').read_bytes())
    changes, expected = {}, {}
    def consider(rel, data, old):
        if old != sha(data):
            changes[rel], expected[rel] = data, old
    with ZipFile(HERE/'payload.zip') as z:
        if sorted(z.namelist()) != sorted(spec['assets']):
            raise ValueError('설치 자료 파일 목록이 다릅니다.')
        for rel, digest in spec['assets'].items():
            data = z.read(rel)
            if sha(data) != digest:
                raise ValueError('자료가 손상되었습니다 · '+rel)
            dest = mod/rel
            old = sha(dest) if dest.is_file() else None
            if old and old != digest:
                raise ValueError('기존 파일과 충돌하여 원본을 보존했습니다 · '+rel)
            consider(rel,data,old)
    for rel, edits in spec['tables'].items():
        dest = mod/rel
        raw = dest.read_bytes() if dest.is_file() else b''
        data, conflicts, count = patch(raw,edits)
        if conflicts:
            raise ValueError('기존 번역과 충돌 · '+rel+' · '+', '.join(conflicts))
        if count:
            consider(rel,data,sha(raw) if dest.is_file() else None)
    regrel = 'dcm90_registry.tsv'
    reg = (mod/regrel).read_bytes()
    consider(regrel,registry_bytes(reg,spec['registry']),sha(reg))
    dllrel = 'SeaPower.UnitUnlock.dll'
    dll = (mod/dllrel).read_bytes()
    consider(dllrel,update_host(dll),sha(dll))
    return changes, ['소련 함선 3종 · 캠페인 등록 및 함선별 상한 1척 · 검색어: 아조프, 1293, 리더급'], expected
