"""Collect the selected game data locally without changing the Sea Power installation."""
import argparse
import csv
import hashlib
import io
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from steam_paths import locate, steam_locations

HERE = Path(__file__).resolve().parent
LIMIT = 24 * 1024 * 1024
TOTAL_LIMIT = 128 * 1024 * 1024


def rows(name):
    with (HERE / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def within(root, relative):
    rel = PurePosixPath(relative)
    if (not rel.parts or rel.is_absolute() or '..' in rel.parts or ':' in relative or '\\' in relative):
        raise ValueError('허용되지 않는 상대 경로')
    root = root.resolve()
    path = root.joinpath(*rel.parts).resolve()
    if root not in path.parents:
        raise ValueError('자료 경로가 지정 폴더 밖에 있습니다')
    return path


def game_assets(workshops):
    found = []
    for workshop in workshops:
        apps = workshop.parent.parent.parent
        name = 'Sea Power'
        manifest = apps / 'appmanifest_1286220.acf'
        if manifest.is_file():
            match = re.search(r'"installdir"\s*"([^"]+)"', manifest.read_text(encoding='utf-8-sig', errors='replace'))
            if match and re.fullmatch(r'[\w .-]+', match[1]) and match[1] not in {'.', '..'}:
                name = match[1]
        assets = apps / 'common' / name / 'Sea Power_Data' / 'StreamingAssets'
        if assets.is_dir() and assets not in found:
            found.append(assets)
    return found


def sources(workshops):
    for row in rows('sources.csv'):
        wid, rel = row['창작마당 ID'], row['모드 내 경로']
        if not wid.isascii() or not wid.isdigit():
            raise ValueError('창작마당 ID 형식 오류')
        matches = [(i, root) for i, root in enumerate(workshops, 1) if (root / wid).is_dir()]
        if not matches:
            yield 'Workshop/' + wid + '/' + rel, None, row['텍스트 SHA256'], int(row['바이트'])
            continue
        for i, root in matches:
            entry = 'Steam-' + str(i) + '/' + wid + '/' + rel
            yield entry, within(root, wid + '/' + rel), row['텍스트 SHA256'], int(row['바이트'])
    keys = {r['파일 키'] for r in rows('units.csv')}
    for i, assets in enumerate(game_assets(workshops), 1):
        for mod in ('DCM_UnitUnlock_Kotlin','original'):
            root = assets / mod
            prefix = 'Game-' + str(i) + '/' + mod + '/'
            if mod == 'DCM_UnitUnlock_Kotlin':
                rel = 'dcm90_registry.tsv'
                yield prefix + rel, within(root, rel), '', None
            for key in sorted(keys):
                for ext in ('.png','.jpg','.jpeg','.dds'):
                    rel = 'ui/profiles/' + key + ext
                    path = within(root, rel)
                    if path.is_file():
                        yield prefix + rel, path, '', None


def collect(workshops, target):
    log = []
    stored = total = 0
    with NamedTemporaryFile(dir=target.parent, delete=False, suffix='.part') as temp:
        temporary = Path(temp.name)
    try:
        with ZipFile(temporary, 'w', ZIP_DEFLATED) as archive:
            for name, path, expected, expected_size in sources(workshops):
                actual = ''
                size = ''
                status = '파일 없음'
                if path is not None:
                    try:
                        size = path.stat().st_size
                        if size > LIMIT or total + size > TOTAL_LIMIT:
                            status = '용량 한도 초과'
                        else:
                            with path.open('rb') as src:
                                data = src.read(min(LIMIT, TOTAL_LIMIT - total) + 1)
                            size = len(data)
                            if size > LIMIT or total + size > TOTAL_LIMIT:
                                raise ValueError('읽는 동안 용량 변경')
                            actual = hashlib.sha256(data).hexdigest()
                            if expected:
                                status = '스캔과 일치' if actual == expected else '스캔 이후 변경'
                            elif expected_size is not None:
                                status = '크기 일치 · 원 해시 없음' if size == expected_size else '스캔 이후 크기 변경'
                            else:
                                status = '현재 게임 설치본'
                            archive.writestr(name,data)
                            total += size
                            stored += 1
                    except FileNotFoundError:
                        pass
                    except (OSError, ValueError) as error:
                        status = '읽기 실패 · ' + type(error).__name__
                log.append((name,status,size,expected,actual))
            buffer = io.StringIO(newline='')
            writer = csv.writer(buffer)
            writer.writerow(['자료 이름','상태','바이트','기존 SHA256','현재 SHA256'])
            writer.writerows(log)
            archive.writestr('수집기록.csv',buffer.getvalue().encode('utf-8-sig'))
        if not stored:
            raise ValueError('수집한 파일이 없습니다. Sea Power 창작마당 경로를 확인해 주세요.')
        if target.exists():
            raise FileExistsError(target)
        # The final filename includes microseconds to avoid overlapping double clicks.
        os.rename(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    print('자료',stored,'개 / 상태', dict(Counter(r[1] for r in log)))
    print('이 대화에 첨부할 파일:',target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workshop', action='append', help='Steam 라이브러리 또는 Sea Power 창작마당 경로')
    args = parser.parse_args()
    roots = locate(args.workshop or steam_locations())
    if not roots and not args.workshop:
        roots = locate([input('Sea Power의 steamapps/workshop/content/1286220 폴더 경로를 입력하세요\n> ')])
    if not roots:
        parser.error('Sea Power 창작마당 폴더를 찾지 못했습니다.')
    try:
        output = 'Workshop_1차_원본자료_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.zip'
        collect(roots,HERE / output)
    except (OSError,ValueError) as exc:
        parser.exit(1,'수집을 마치지 못했습니다. ' + str(exc) + '\n')
