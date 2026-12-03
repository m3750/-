"""Verify the saved work and optionally replay the selection plan with a reviewed KUH-1 INI."""
import argparse
import csv
import hashlib
import io
import json
import re
import tempfile
import zipfile
from pathlib import Path
from tools.stage_followup import AIRFRAME, HIDE, ROOT, TABLES, UNIT, planned_files


def read_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))


def system_names(data):
    section = ''
    result = {}
    for line in data.decode('utf-8-sig').splitlines():
        if line.startswith('['):
            section = line[1:].partition(']')[0]
        if line.startswith('SystemName='):
            result[section] = line.partition('=')[2].strip()
    return result


def verify_field_evidence():
    with zipfile.ZipFile(ROOT / 'field_evidence.zip') as files:
        report = files.read('DCM90s_Group16_Result.zip')
        assert hashlib.sha256(report).hexdigest() == '9faef929b5d50ff3b873c8255cfacefc2edd9df5e74f85e54071d106e5944225'
        with zipfile.ZipFile(io.BytesIO(report)) as z:
            installed = read_rows(z.read('유닛800_설치대조.csv'))
            assert [int(r['순번']) for r in installed] == list(range(1, 801))
            assert len({r['설치ID'] for r in installed}) == 800
            assert all((r['등록'], r['본체 대조'], r['변형·편대 대조']) == ('등록', '일치', '일치') for r in installed)
        entries = read_rows((ROOT / 'system_evidence.csv').read_bytes())
        def burke(group):
            matches = [n for n in files.namelist() if n.startswith(group + '/') and n.endswith('_1991.ini')]
            assert len(matches) == 1
            return system_names(files.read(matches[0]))
        original, integrated = burke('supplier'), burke('integrated')
        assert {r['통합 장비 ID'] for r in entries} == {v for v in integrated.values() if v.startswith('d17s_')}
        for r in entries:
            sections = [k for k, v in integrated.items() if v == r['통합 장비 ID']]
            assert sections == r['원본·통합본 대응 섹션'].split(', ')
            assert all(original[k] == r['공급 원본 SystemName'] for k in sections)
        for group, filename in [('supplier', 'rok_kuh1'), ('review', UNIT), ('integrated', UNIT)]:
            body = files.read(f'{group}/{filename}.ini').decode('utf-8-sig')
            for key in ('Rotor1_Blade1', 'Rotor1_Blade2'):
                assert len(re.findall('^' + key + '=', body, re.MULTILINE)) == 2
            assert 'Rotor1_DiscModel=Rotor_Disc' in body and '[Rotor_Disc]' not in body
    print('800종 설치 보고서와 버크 장비 공급 원본 대조, 수리온 로터 선언 확인')


def verify():
    verify_field_evidence()
    for folder, section, evidence, key, separator, fields, count in (
        ('systemgroups', 'SystemNames', 'system_evidence.csv', '통합 장비 ID', '|', 3, 13),
        ('ammunition_names', 'AmmunitionNames', 'ammunition_evidence.csv', '탄약 ID', ',', 4, 7),
    ):
        expected = {r[key] for r in read_rows((ROOT / evidence).read_bytes())}
        assert len(expected) == count
        for lang in ('ko', 'en'):
            file = ROOT / 'overlay' / ('language_' + lang) / folder / 'dcm90s_ddg51_review.ini'
            head, *lines = file.read_text(encoding='utf-8').splitlines()
            assert head == f'[{section}]'
            assert len(lines) == count and {l.split('=', 1)[0] for l in lines} == expected
            for line in lines:
                cols = line.split('=', 1)[1].split(separator)
                assert len(cols) == fields and all(c.strip() for c in cols)
    with zipfile.ZipFile(ROOT / 'group17_inputs.zip') as z:
        assert z.testzip() is None
        queue = (ROOT / 'group17_queue.csv').read_bytes()
        assert z.read('group17_queue.csv') == queue
        rows = read_rows(queue)
        assert [int(r['순번']) for r in rows] == list(range(801, 851))
        assert len({r['설치ID'] for r in rows}) == 50
        registry = json.loads((ROOT / 'group17_language_registry.json').read_bytes())
        assert set(registry) == {r['설치ID'] for r in rows}
        for r in rows:
            record = registry[r['설치ID']]
            assert record['ordinal'] == int(r['순번']) and record['registry'][1][0] == r['설치ID']
        for r in rows:
            for key in ('본체 SHA256', '변형·편대 SHA256', '공급 본체 SHA256', '공급 변형·편대 SHA256'):
                digest = r[key]
                assert hashlib.sha256(z.read('sha256/' + digest)).hexdigest() == digest
    print('한·영 장비명 13개씩, 탄약명 7개씩, 17번 입력 50종 및 지문 200개 일치')


def replay(ini):
    with tempfile.TemporaryDirectory() as tmp:
        mod = Path(tmp)
        main = mod / AIRFRAME
        main.parent.mkdir()
        main.write_bytes(ini.read_bytes())
        keep = b'other\tabc\r\n' + UNIT.encode() + b'_sibling\tabc\r\n'
        for rel in TABLES:
            dest = mod / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b'\xef\xbb\xbf' + UNIT.encode() + b'\trecord\r\n' + keep)
        diff = planned_files(mod)
        assert set(diff) == {AIRFRAME, *TABLES, *(p.relative_to(ROOT / 'overlay').as_posix() for p in (ROOT / 'overlay').rglob('*.ini'))}
        assert all(diff[rel] == b'\xef\xbb\xbf' + keep for rel in TABLES)
        assert HIDE in diff[AIRFRAME]
        for rel, data in diff.items():
            file = mod / rel
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        assert not planned_files(mod)
        main.write_bytes(main.read_bytes() + b'#custom')
        try:
            planned_files(mod)
        except ValueError:
            pass
        else:
            raise AssertionError('unreviewed version accepted')
    print('수리온 선별 제외, 동명 접두사 보존, 재실행 및 타 판본 보존 검증')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--surion', type=Path)
    args = parser.parse_args()
    verify()
    if args.surion:
        replay(args.surion)
