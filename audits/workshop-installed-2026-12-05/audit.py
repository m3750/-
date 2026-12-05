"""Read the inventory made by scan_workshop.py. Write a first-batch audit and a collection list."""
import argparse
import csv
import io
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PACKS = {
    '3827916345': 'SAAB 32 Lansen',
    '3831543486': 'SAAB 35 Draken',
    '3844882150': 'Warsaw Pact Air Power',
    '3847338228': 'SA Navy Valour-class Frigate',
}
RELATED = {'sov_mi8tv': 'wp_mi-8tv', 'sov_il28': 'idn_il-28',
           'sov_il28t': 'idn_il-28t', 'sov_mig19s': 'idn_mig-19'}
COMPARE = set(RELATED.values()) | {
    'rokn_dd_chungbuk', 'rokn_dd_gangwon', 'swe_fs_stockholm',
    'wp_bpk_kashin2', 'wp_rkr_kirov_improved', 'fi_nuoli', 'fi_turunmaa',
}
ID, KEY, PATH = '창작마당 ID', '파일 키', '모드 내 경로'


def read_rows(archive, name):
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline='')))


def write_csv(folder, name, header, rows):
    with (folder / name).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def analyze(source, out):
    out.mkdir(parents=True, exist_ok=True)
    with ZipFile(source) as archive:
        files = read_rows(archive, '파일목록.csv')
        units = read_rows(archive, '유닛_INI_후보.csv')
        mods = read_rows(archive, '모드별_설치현황.csv')
        errors = read_rows(archive, '읽기오류.csv')
    catalog = {(r['라이브러리'], r[ID], r[PATH].casefold()) for r in files}
    by_key = defaultdict(list)
    main = []
    for row in units:
        path = PurePosixPath(row[PATH].casefold())
        if path.parent.name != row['폴더 종류']:
            continue
        by_key[row['폴더 종류'], row[KEY]].append(row)
        if row[ID] in PACKS:
            main.append(row)
    focus_keys = {r[KEY] for r in main}
    profile_paths = defaultdict(list)
    for row in files:
        p = PurePosixPath(row[PATH].casefold())
        if p.parent.parts[-2:] == ('ui', 'profiles') and p.suffix in ('.png','.jpg','.jpeg','.dds') and p.stem in focus_keys:
            profile_paths[p.stem].append((row[ID],row[PATH]))
    comparisons = set()
    report = []
    for row in main:
        key, wid = row[KEY], row[ID]
        others = [r for r in by_key[row['폴더 종류'], key] if r[ID] != wid]
        equal = sorted({r[ID] for r in others if r['SHA256'] == row['SHA256']})
        different = sorted({r[ID] for r in others if r['SHA256'] != row['SHA256']})
        comparisons.update((r[ID], key) for r in others)
        sidecars = []
        for suffix in ('_variants.ini', '_squadrons.ini'):
            paired = row[PATH][:-4].casefold() + suffix
            if (row['라이브러리'], wid, paired) in catalog:
                sidecars.append(paired)
        report.append([PACKS[wid], wid, key, row[PATH], ' | '.join(sidecars),
                       row['같은 이름의 기존 등록 ID'], ' | '.join(equal),
                       ' | '.join(different), RELATED.get(key, ''),
                       ' | '.join(w + '/' + p for w,p in profile_paths[key]), row['SHA256']])
    write_csv(out,'units.csv',['팩',ID,KEY,'주 설정','확인한 편제·형식 파일','4.8.6 동일 키 등록 ID',
              '동일 SHA256인 타 모드 ID','다른 SHA256인 타 모드 ID','대조할 유사 기종 키',
              '설치 목록 내 같은 키의 미리보기','주 설정 SHA256'],report)
    conflicts = []
    for (kind,key), rows in sorted(by_key.items()):
        ids = sorted({r[ID] for r in rows})
        if len(ids) > 1:
            num = len({r['SHA256'] for r in rows})
            conflicts.append([kind,key,len(ids),num,'동일' if num==1 else '내용 차이', ' | '.join(ids)])
    write_csv(out,'overlaps.csv',['폴더',KEY,'모드 수','서로 다른 해시 수','주 INI','모드 ID'],conflicts)
    installed = [r for r in mods if r['상태']=='후보 목록']
    write_csv(out,'installed_candidates.csv',[ID,'제목','파일 수','우선 팩'],
              [[r[ID],r['목록 제목'],r['전체 파일 수'],'예' if r[ID] in PACKS else ''] for r in installed])

    selected = []
    for r in files:
        wid, path = r[ID], PurePosixPath(r[PATH].casefold())
        top = path.parts[0]
        role = ''
        if wid in PACKS and (path.name in {'_info.ini','credits.txt'} or
                (r['텍스트 SHA256'] and top in {'aircraft','vessels','systems','ammunition','animations',
                'assets','ships','ui','language_ko','language_en'})):
            role = '우선 팩 설정'
        if (wid, r[PATH]) in profile_paths.get(path.stem, ()):
            role = '미리보기'
        if path.suffix == '.ini' and path.parent.name in {'aircraft','vessels','helicopters','submarines'}:
            key = path.stem
            for ending in ('_variants','_squadrons'):
                if key.endswith(ending):
                    key = key[:-len(ending)]
                    break
            if wid not in PACKS and ((wid,key) in comparisons or key in COMPARE):
                role = '비교용 설정'
        if role:
            selected.append([r['라이브러리'],wid,r[PATH],r['바이트'],r['텍스트 SHA256'],role])
    write_csv(out,'sources.csv',['라이브러리',ID,PATH,'바이트','텍스트 SHA256','용도'],selected)
    print('모드 상태',dict(Counter(r['상태'] for r in mods)))
    print('전체 파일',len(files),'읽기 오류',len(errors),'우선 팩 주 설정',len(report))
    print('동일 이름 등록',sum(bool(r[5]) for r in report),'타 모드 주 설정 일치',sum(bool(r[6]) for r in report))
    print('설치 모드 간 주 설정',dict(Counter(r[4] for r in conflicts)))
    print('자료 수집 대상',len(selected),'파일 바이트',sum(int(r[3]) for r in selected))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scan', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    analyze(args.scan, args.output)
