"""Sea Power EA-6B ECM file audit. Output goes to a new text file only."""
import argparse
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import os
import re
import sys

APP = "1286220"
PROWLER = re.compile(r"ea[ _-]?6b|prowler|프라울러", re.I)
SYSTEMS = {"an/alq-99", "an_alq_99_icap_ii_blk_89", "an_alq_99_icap_iii"}
HEADER = re.compile(r"^\s*\[([^\]]+)\]")


def read_text(path):
    data = path.read_bytes()
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('cp949', errors='replace')


def sections(content):
    result = defaultdict(dict)
    section = ""
    for line in content.splitlines():
        header = HEADER.match(line)
        if header:
            section = header[1].strip().casefold()
        elif '=' in line and not line.lstrip().startswith(('#', ';', '//')):
            key, value = line.split('=', 1)
            result[section][key.strip().casefold()] = re.split(r'//|\s[#;]', value)[0].strip()
    return result


def steam_apps():
    import winreg
    steam = []
    for hive, key, value in (
        (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
        (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath'),
    ):
        try:
            with winreg.OpenKey(hive, key) as handle:
                steam.append(Path(winreg.QueryValueEx(handle, value)[0]))
        except OSError:
            pass
    for key in ('ProgramFiles(x86)', 'ProgramFiles'):
        if key in os.environ:
            steam.append(Path(os.environ[key]) / 'Steam')
    apps = []
    for root in dict.fromkeys(steam):
        apps.append(root / 'steamapps')
        vdf = root / 'steamapps/libraryfolders.vdf'
        if vdf.exists():
            for entry in re.findall(r'"path"\s*"([^"]+)"', read_text(vdf)):
                apps.append(Path(entry.replace('\\\\', '\\')) / 'steamapps')
    return list(dict.fromkeys(apps))


def asset_dir(path):
    for folder in (path, path / 'Sea Power_Data/StreamingAssets', path / 'StreamingAssets', path.parent):
        if (folder / 'original').is_dir():
            return folder.resolve()
    return None


def settings_entries(path):
    if path is None or not path.is_file():
        return None
    order = sections(read_text(path)).get('loadorder', {})
    if 'numberofmodfiles' not in order:
        return None
    records = []
    for i in range(1, int(order['numberofmodfiles']) + 1):
        raw = order.get('mod%ddirectory' % i, '')
        values = [s.strip() for s in raw.split(',')]
        if len(values) < 2 or values[1].casefold() not in ('true','false','1','0'):
            raise ValueError('로드 순서 항목을 해석할 수 없습니다: Mod%dDirectory' % i)
        if values[1].casefold() in ('true','1'):
            records.append((i, values[0], values[2] if len(values)>2 else '0'))
    return records


def inspect(assets, workshops, settings):
    notes, air, candidates, output = [], [], [], []
    searches = {}
    for workshop in workshops:
        if workshop.is_dir():
            for root in workshop.iterdir():
                if root.is_dir():
                    searches.setdefault(root.name.casefold(), []).append(root)
    local = {p.name.casefold():p for p in assets.iterdir() if p.is_dir()}
    layers = [(local['original'], '게임 원본')]
    try:
        ordered = settings_entries(settings)
    except (OSError, ValueError) as error:
        ordered = None
        notes.append(str(error))
    if ordered is None:
        notes.append('현재 LoadOrder를 확인할 수 없어 설치 폴더를 후보로 수집했습니다. 활성 여부 미확인.')
        for root in list(local.values()) + [p for paths in searches.values() for p in paths]:
            if root not in (local['original'], local.get('user')):
                layers.append((root, '활성 미확인'))
    else:
        # The virtual sensor table walks the saved layer list from the end to the beginning.
        for idx, name, workshop_id in reversed(ordered):
            choices = searches.get(workshop_id, []) if workshop_id not in ('', '0') else []
            if not choices:
                choices = [local[name.casefold()]] if name.casefold() in local else searches.get(name.casefold(), [])
            if len(choices) != 1:
                notes.append(f'활성 {idx} {name} ({workshop_id}): 설치 위치 {len(choices)}개 확인. 최종값 확인 필요.')
            for root in choices:
                if root not in (local['original'], local.get('user')):
                    layers.append((root, f'활성 {idx}'))
    if 'user' in local:
        layers.append((local['user'], '사용자 폴더'))
    layers = list(dict.fromkeys(layers))
    wanted = SYSTEMS.copy()
    for root, status in layers:
        label = f'{root.name} [{status}]'
        for dirname in ('aircraft', 'aircraft_overwrite'):
            folder = root / dirname
            if not folder.is_dir():
                continue
            for p in folder.glob('*.ini'):
                if not PROWLER.search(p.stem) or 'squadron' in p.stem.lower():
                    continue
                rel = p.relative_to(root).as_posix()
                try:
                    raw = read_text(p)
                except OSError:
                    notes.append(f'읽기 실패 {label}/{rel}')
                    continue
                cfg = sections(raw)
                keys = []
                for sec, row in cfg.items():
                    name = row.get('systemname', '')
                    if name and (row.get('type','').upper() == 'ECM' or 'alq' in name.lower()):
                        wanted.add(name.casefold())
                        keys.append(f"{sec}={name} ({row.get('type','?')})")
                alias = next((l.strip() for l in raw.splitlines() if l.lstrip().startswith('#!alias')), '')
                loads = ', '.join(v['availableloadouts'] for v in cfg.values() if 'availableloadouts' in v)
                disabled = [f'{k}={val}' for row in cfg.values() for k, val in row.items()
                            if k.endswith('_sensorstoremove')]
                if disabled:
                    loads += '  (' + ', '.join(disabled) + ')'
                air.append(f"{label}/{rel}  {alias or ' / '.join(keys) or '센서 직접 기재 없음'}" + (f'  | 프리셋 {loads}' if loads else ''))
    ranks = {}
    for rank, (root, status) in enumerate(layers):
        systems = root / 'systems'
        paths = [systems / 'sensors.ini'] + list((systems / 'sensors').glob('*.ini'))
        for p in paths:
            if not p.is_file():
                continue
            label = f'{root.name} [{status}]/{p.relative_to(root).as_posix()}'
            ranks[label] = (rank, int(p.parent != systems))
            try:
                raw = read_text(p)
            except OSError:
                notes.append('읽기 실패 ' + label)
                continue
            matches = [(key, row, label) for key, row in sections(raw).items()
                       if key in wanted or re.search(r'alq[-_/ ]?99', key)]
            directive = raw.lstrip().splitlines()[:1]
            if directive and directive[0].startswith('#!') and (matches or directive[0].startswith('#!alias')):
                notes.append('센서 파일 상속 확인 필요 ' + label + ': ' + directive[0])
            candidates.extend(matches)
    output.extend(['EA-6B 프라울러 ECM 설치본 대조', '범위 단위: MaxRange = km. 1 NM = 1.852 km.',
                   '', '[기체 · 장착 센서 · 프리셋]', *(air or ['기체 자료를 찾지 못했습니다.']),
                   '', '[센서별 후보 · 파일 출처]'])
    if not candidates:
        notes.append('해당 센서 정의를 찾지 못했습니다.')
    for key, row, label in candidates:
        value = row.get('maxrange','')
        try:
            distance = f'{float(value):g} km / {float(value)/1.852:.1f} NM'
        except ValueError:
            distance = value or 'MaxRange 항목 없음'
        output.append(f'{key} | {row.get("kind","?")} / {row.get("type","?")} | {distance} | {label}')
    output.extend(['', '[설정 파일 대조 요약]'])
    for key in sorted(wanted):
        hits = [(r['maxrange'],source) for name,r,source in candidates if key==name and 'maxrange' in r]
        if hits:
            values = ', '.join(dict.fromkeys(v for v,_ in hits))
            output.append(f'{key}: 발견한 MaxRange = {values} km')
            if ordered is not None and not notes:
                top = max(ranks[source] for _, source in hits)
                preferred = [(v, source) for v, source in hits if ranks[source] == top]
                if len({v for v, _ in preferred}) == 1:
                    output.append('  저장 순서 기준: ' + preferred[0][0] + ' km (' + ', '.join(source for _, source in preferred) + ')')
                else:
                    output.append('  같은 모드의 같은 우선순위에 서로 다른 값이 있어 최종값 보류.')
        else:
            output.append(f'{key}: MaxRange 기재 없음')
    output.extend(['', '[확인 범위]', *(notes or ['저장된 활성 모드 목록을 읽었습니다.']),
                   '원본 및 활성 폴더의 일반 INI 설정을 수집합니다. 런타임 수정과 임무 전용 덮어쓰기는 별도로 확인해야 합니다.',
                   '같은 센서에 값이 여러 개면 센서별 후보의 모드 순번과 파일 경로를 함께 확인하세요.'])
    return '\n'.join(output)+'\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path)
    parser.add_argument('--settings', type=Path)
    parser.add_argument('--workshop', type=Path, action='append', default=[])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    apps = steam_apps() if os.name == 'nt' else []
    games = []
    for app in apps:
        game = app / 'common/Sea Power'
        manifest = app / ('appmanifest_' + APP + '.acf')
        if manifest.is_file():
            name = re.search(r'"installdir"\s*"([^"]+)"', read_text(manifest))
            if name:
                game = app / 'common' / name[1]
        assets = asset_dir(game)
        if assets and assets not in games:
            games.append(assets)
    if args.game:
        assets = asset_dir(args.game)
    elif len(games)==1:
        assets = games[0]
    else:
        assets = asset_dir(Path(input('Sea Power 게임 설치 폴더를 붙여넣으세요: ').strip().strip('"')))
    if assets is None:
        raise ValueError('Sea Power_Data/StreamingAssets/original 폴더를 찾지 못했습니다.')
    apps += [p for p in assets.parents if p.name.lower() == 'steamapps']
    workshops = list(dict.fromkeys(args.workshop + [p/'workshop/content'/APP for p in apps]))
    profile = Path(os.environ.get('USERPROFILE',str(Path.home()))) / 'AppData/LocalLow/Triassic Games/Sea Power'
    settings = args.settings or profile / 'usersettings.ini'
    report = inspect(assets, workshops, settings)
    outfile = args.output or Path(__file__).resolve().parent / ('Prowler_ECM_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.txt')
    with outfile.open('x',encoding='utf-8-sig') as f:
        f.write(report)
    print('점검 결과:', outfile)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, EOFError) as exc:
        sys.exit('점검 중단: ' + str(exc))
