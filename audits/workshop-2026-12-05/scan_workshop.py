"""Read local Sea Power Workshop folders and export a ZIP of CSV inventories."""
import argparse
import csv
import hashlib
import io
import os
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_ID = '1286220'
UNIT_DIRS = {'vessels', 'aircraft', 'helicopters', 'submarines', 'landunits', 'land_units'}
CONFIG_EXT = {'.ini', '.json', '.tsv', '.csv', '.xml', '.txt', '.yaml', '.yml'}
SECTIONS = {'missions', 'campaigns', 'scenarios', 'weapons', 'sensors', 'ammunition',
            'ui', 'language_ko', 'language_en', 'models', 'textures', 'audio'} | UNIT_DIRS


def steam_locations():
    roots = []
    if os.name == 'nt':
        import winreg
        for hive, key, attr in [(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath')]:
            try:
                with winreg.OpenKey(hive, key) as registry:
                    roots.append(Path(winreg.QueryValueEx(registry, attr)[0]))
            except OSError:
                continue
        for var in ('ProgramFiles(x86)', 'ProgramFiles'):
            if os.environ.get(var):
                roots.append(Path(os.environ[var])/'Steam')
    else:
        roots.extend([Path.home()/'.local/share/Steam', Path.home()/'.steam/steam'])
    libraries = list(roots)
    for root in roots:
        config = root/'steamapps/libraryfolders.vdf'
        if config.is_file():
            for value in re.findall(r'"path"\s*"([^"]+)"', config.read_text(encoding='utf-8-sig', errors='replace')):
                libraries.append(Path(value.replace('\\\\', '\\')))
    return libraries


def locate(paths):
    locations = []
    for path in paths:
        path = Path(str(path).strip().strip('"')).expanduser()
        options = [path/'steamapps/workshop/content'/APP_ID, path/'workshop/content'/APP_ID,
                   path/'content'/APP_ID, path/APP_ID]
        if path.name == APP_ID:
            options.insert(0, path)
        existing = next((p.resolve() for p in options if p.is_dir()), None)
        if existing and existing not in locations:
            locations.append(existing)
    return locations


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda: src.read(131072), b''):
            h.update(block)
    return h.hexdigest()


def matching_section(rel):
    parents = [part.casefold() for part in rel.parts[:-1]]
    for name in ('missions', 'scenarios', 'campaigns'):
        if name in parents:
            return name
    return next((s for s in parents if s in SECTIONS), '')


def collect(roots, titles, registry_keys):
    mods, files, configs, errors = [], [], [], []
    occurrences = defaultdict(list)
    installed = set()
    for n, root in enumerate(roots, 1):
        library = 'Steam-' + str(n)
        for folder in sorted(root.iterdir(), key=lambda p:p.name):
            if not folder.name.isdecimal() or not folder.is_dir():
                continue
            wid = folder.name
            installed.add(wid)
            counts = Counter()
            def on_error(err):
                errors.append([library, wid, Path(err.filename).name if err.filename else '', type(err).__name__])
            for dirname, directories, names in os.walk(folder, onerror=on_error):
                directories.sort()
                for name in sorted(names):
                    file = Path(dirname)/name
                    rel = file.relative_to(folder)
                    section = matching_section(rel)
                    try:
                        size = file.stat().st_size
                        fingerprint = digest(file) if file.suffix.casefold() in CONFIG_EXT else ''
                    except OSError as err:
                        errors.append([library, wid, rel.as_posix(), type(err).__name__])
                        continue
                    counts['files'] += 1
                    counts[section] += 1
                    files.append([library, wid, rel.as_posix(), size, fingerprint])
                    if section not in UNIT_DIRS or file.suffix.casefold() != '.ini':
                        continue
                    key = file.stem.casefold()
                    if key.endswith(('_squadrons', '_variants', '_names', '_mounts', '_loadouts')) or key in ('names','_info'):
                        continue
                    candidate = [library, wid, section, key, rel.as_posix(), fingerprint, registry_keys.get(key, '')]
                    configs.append(candidate)
                    occurrences[(section, key)].append(candidate)
            mods.append([library,wid,titles.get(wid,''),'후보 목록' if wid in titles else '기존 설치분',
                         counts['files'],sum(counts[s] for s in UNIT_DIRS),counts['missions']+counts['scenarios']+counts['campaigns']])
    for wid in titles.keys() - installed:
        mods.append(['',wid,titles[wid],'스캔 폴더에 없음','','',''])
    shared = []
    for (section,key), rows in sorted(occurrences.items()):
        if len({(r[0],r[1],r[4]) for r in rows})<2:
            continue
        status = '바이트 일치' if len({r[5] for r in rows})==1 else '내용 다름 · 선택 검토'
        for r in rows:
            shared.append([section,key,status,*r[:2],r[4],r[5]])
    return {
        '모드별_설치현황.csv': (['라이브러리','창작마당 ID','목록 제목','상태','전체 파일 수','유닛 폴더 파일 수','미션·캠페인 파일 수'], sorted(mods)),
        '파일목록.csv': (['라이브러리','창작마당 ID','모드 내 경로','바이트','텍스트 SHA256'], files),
        '유닛_INI_후보.csv': (['라이브러리','창작마당 ID','폴더 종류','파일 키','모드 내 경로','SHA256','같은 이름의 기존 등록 ID'], configs),
        '겹치는_정의_후보.csv': (['폴더 종류','파일 키','판정','라이브러리','창작마당 ID','모드 내 경로','SHA256'],shared),
        '읽기오류.csv': (['라이브러리','창작마당 ID','모드 내 경로','오류'], errors)}


def read_index(path, key, value):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return {row[key]:row[value] for row in csv.DictReader(src)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workshop', type=Path, action='append', help='Steam 라이브러리 또는 1286220 폴더. 여러 번 지정 가능')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.workshop:
        roots=[]
        for given in args.workshop:
            found=locate([given])
            if not found:
                parser.error('Sea Power 창작마당 폴더를 찾지 못했습니다: '+str(given))
            roots.extend(p for p in found if p not in roots)
    else:
        roots=locate(steam_locations())
        if not roots and sys.stdin.isatty():
            roots=locate([input('Steam 라이브러리 또는 steamapps/workshop/content/1286220 폴더 경로\n> ')])
    if not roots:
        parser.error('Sea Power 창작마당 폴더를 찾지 못했습니다. --workshop 옵션으로 경로를 지정하세요.')
    tables = collect(roots, read_index(HERE/'출처목록.csv','ID','제목'),
                     read_index(HERE/'등록키.csv','파일 키','등록 ID'))
    target=args.output or HERE/('Workshop_점검결과_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip')
    with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name,(headers, rows) in tables.items():
            stream=io.StringIO(newline='')
            writer=csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(rows)
            archive.writestr(name,stream.getvalue().encode('utf-8-sig'))
    print('점검 결과:',target)


if __name__=='__main__':
    main()
