"""Rebuild the Korean review from a unit roster, archived preview index and source notes."""
import argparse
import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_URL = 'https://steamcommunity.com/sharedfiles/filedetails/?id='
PLATFORM = {'항공기': 'air', '수상함': 'ship', '잠수함': 'sub'}
WARSAW_SINGLES = set('3841609974 3843183680 3844845514 3843049751 3843115243 3840530663 3842652961 3841103502 3841089493'.split())


def read_rows(path, sep=','):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source, delimiter=sep))


def write_rows(path, headings, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(headings)
        writer.writerows(rows)


def review(baseline, previews, output):
    roster = read_rows(baseline)
    rules = read_rows(HERE/'검토기준.tsv', '\t')
    sources = {r['ID']:r for r in read_rows(HERE/'출처목록.csv')}
    if set(sources) != {r['ID'] for r in rules}:
        raise ValueError('링크 목록과 대조 규칙의 ID가 다릅니다.')
    image_keys = defaultdict(set)
    for raw, (_, _, providers, _, _, _) in json.loads(gzip.decompress(previews.read_bytes())).items():
        for workshop_id, _ in providers:
            image_keys[workshop_id].add(raw)
    summary, detail = [], []
    for rule in rules:
        wid, kind, purpose = rule['ID'], rule['종류'], rule['분류']
        src = sources[wid]
        expr = rule['원본키·이름 검색식']
        pattern = re.compile(expr, re.I) if expr else None
        matched = []
        for row in roster:
            if kind in PLATFORM and PLATFORM[kind] != row['구분']:
                continue
            raw, name = row['원본 ID'], row['표시 이름']
            reasons = []
            if pattern and (pattern.search(raw) or pattern.search(name)):
                reasons.append('이름·형식 후보')
            if raw in image_keys[wid]:
                reasons.append('동일 창작마당 ID의 미리보기 출처 기록')
            if reasons:
                matched.append(raw)
                detail.append([wid, src['제목'], row['등록 ID'], raw, name, row['국가'], row['도입연도'], ' / '.join(reasons)])
        if wid in WARSAW_SINGLES:
            action = '통합팩과 택일'
        elif purpose in ('시나리오', '시스템', '구버전', '조건부 대체', '도색·편대', '장비 개장', '구성 확인'):
            action = purpose + ' 별도 검토'
        elif purpose == '묶음':
            action = '팩 내부 형식별 대조'
        elif matched:
            action = '기존 계열·파생형 대조'
        else:
            action = '신규 후보 · 파일 대조 필요'
        notes = rule['대조 메모']
        if wid in WARSAW_SINGLES:
            notes += ' / Warsaw Pact Air Power와 동일 ID인 개별판으로 안내됨'
        summary.append([wid, src['제목'], purpose, kind, action, len(matched), len(set(matched)),
                        ' | '.join(dict.fromkeys(matched)), notes, src['링크 횟수'], src['공개 조회'],
                        src['필수 항목(확인분)'], src['후속판'], BASE_URL+wid, src['추가 근거']])
    output.mkdir(exist_ok=True, parents=True)
    write_rows(output/'구독전_106개_점검표.csv',
               ['창작마당 ID','제목','분류','종류','검토 결과','대조 등록 행','대조 원본 키 수','관련 원본 키','검토 메모','입력 링크 횟수','공개 조회','필수 항목(확인분)','후속판','창작마당 URL','추가 근거'], summary)
    write_rows(output/'기존등록_대조상세.csv',
               ['창작마당 ID','모드명','기존 등록 ID','기존 원본 ID','표시 이름','등록 국가','도입연도','대조 근거'], detail)
    return Counter(r[4] for r in summary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roster', type=Path)
    parser.add_argument('assets_json_gz', type=Path)
    parser.add_argument('--output', type=Path, default=HERE)
    args = parser.parse_args()
    print(review(args.roster, args.assets_json_gz, args.output))
