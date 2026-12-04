"""Read-only Group 20 comparison of installed files and optional Workshop PNGs."""
import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

def read_rows(name):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def locate(mod, rel):
    for root in (mod, mod.parent / 'original'):
        path = root / rel
        if path.is_file():
            return path
    return None

def check(mod, workshop):
    if not mod.is_dir() or not (mod/'dcm90_registry.tsv').is_file():
        raise ValueError('dcm90_registry.tsv가 있는 모드 폴더를 지정해 주세요.')
    if workshop is not None and not workshop.is_dir():
        raise ValueError('해당 공급 모드의 Workshop 폴더를 지정해 주세요.')
    corrected = {r['경로']: r['수정 후 SHA256'] for r in read_rows('ini_changes.csv')}
    totals = Counter()
    bad = 0

    def record(group, status, rel, detail='', problem=False):
        nonlocal bad
        totals[group, status] += 1
        if problem:
            bad += 1
            print(f'{status}  {rel}  {detail}')

    for row in read_rows('file_evidence.csv'):
        rel = row['통합 상대경로']
        path = locate(mod, rel)
        if path is None:
            record('INI', '없음', rel, problem=True)
            continue
        actual = sha(path)
        if actual == row['통합 SHA256']:
            record('INI', '배포본 일치', rel)
        elif actual == corrected.get(rel):
            record('INI', '20번 수정본 일치', rel)
        else:
            record('INI','내용 다름',rel,f'SHA256={actual}',True)
    for row in read_rows('missing_textures.csv'):
        rel = row['설치 상대경로']
        path = locate(mod, rel)
        if path is None:
            record('PNG','설치 경로에 없음',rel,problem=True)
        elif path.stat().st_size != int(row['크기(바이트)']):
            record('PNG','설치 크기 다름',rel,problem=True)
        elif workshop is None:
            record('PNG','설치 크기 일치',rel)
        else:
            source = workshop / row['공급 상대경로']
            if not source.is_file():
                record('PNG','공급 파일 없음',rel,problem=True)
            elif sha(path) != sha(source):
                record('PNG','공급본과 내용 다름',rel,problem=True)
            else:
                record('PNG','현재 공급본과 내용 일치',rel)
    for (group,status),count in sorted(totals.items()):
        print(f'{group} {status}  {count}')
    return 1 if bad else 0

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mod',type=Path,help='dcm90_registry.tsv가 있는 모드 폴더')
    parser.add_argument('--workshop',type=Path,help='선택 사항. Workshop 3575847216 폴더')
    args=parser.parse_args()
    try:
        raise SystemExit(check(args.mod,args.workshop))
    except (ValueError,OSError) as error:
        parser.exit(2,f'{error}\n')
