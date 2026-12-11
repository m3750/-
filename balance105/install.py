"""Install the DCM90s balance overlay from the extracted release folder."""
import argparse
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ini_delta import edit, canonical

NAME = "DCM90s_Balance105"
HERE = Path(__file__).resolve().parent

def fingerprint(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()

def valid_game(folder):
    return (folder / "Sea Power.exe").is_file() and (folder / "Sea Power_Data" / "StreamingAssets").is_dir()

def steam_libraries():
    import winreg
    roots = []
    for hive, key, value in [
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    ]:
        try:
            with winreg.OpenKey(hive, key) as entry:
                roots.append(Path(winreg.QueryValueEx(entry, value)[0]))
        except OSError:
            pass
    for name in ("ProgramFiles(x86)", "ProgramFiles"):
        if name in os.environ:
            roots.append(Path(os.environ[name]) / "Steam")
    libraries = list(roots)
    for root in roots:
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            body = vdf.read_text(encoding="utf-8-sig", errors="replace")
            for value in re.findall(r'^\s*"(?:path|\d+)"\s*"([^"]+)"', body, re.M):
                libraries.append(Path(value.replace("\\\\", "\\")))
    return list(dict.fromkeys(libraries))

def installed_games():
    libraries = steam_libraries()
    games = [library / "steamapps" / "common" / "Sea Power" for library in libraries]
    return list(dict.fromkeys(game.resolve() for game in games if valid_game(game)))

@contextmanager
def install_lock(data):
    path = data / "DCM90s_Balance105.lock"
    with path.open("a+b") as f:
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("다른 설치가 진행 중입니다. 완료 후 다시 시도해 주세요.") from exc
        yield

NATIVE_HASH = 'c6b7b7b112b7547baf9498688c41cdb102aa1008a3d0c2ee8421062ebd4ae30c'
HOST_HASH = 'cf93d31ae2f84a6539230f7f81ed481d2b44c8a2ef8cb4fda8b237ce9fb9589a'
MARKER = 'balance105-installed.json'
REPORT = 'DCM90s_HF1_설치결과.txt'

def verified_package():
    manifest = json.loads((HERE/'package_hashes.json').read_text(encoding='utf8'))
    for name, sha in manifest.items():
        if fingerprint(HERE/name) != sha:
            raise ValueError(f'배포 파일 검증 실패 ({name}). ZIP을 다시 풀어 주세요.')
    return manifest

def installed_files(directory):
    return {p.relative_to(directory).as_posix(): fingerprint(p) for p in directory.rglob('*') if p.is_file() and p != directory / MARKER}

def resolve_host(assets):
    candidates = [p.parent for p in assets.glob('*/SeaPower.UnitUnlock.dll') if fingerprint(p)==HOST_HASH and (p.parent/'dcm90_registry.tsv').is_file()]
    if len(candidates)!=1:
        raise ValueError('검토된 DCM90s 기본 모드를 하나만 찾을 수 있어야 합니다. 일치하는 폴더 수 '+str(len(candidates))+'. 기존 설치 폴더를 확인하세요.')
    return candidates[0]

def install(game, remove=False):
    if not valid_game(game):
        raise ValueError('Sea Power.exe가 있는 게임 폴더를 선택하세요.')
    data = game/'Sea Power_Data'
    assets = data/'StreamingAssets'
    target = assets/NAME
    with install_lock(data):
        if target.is_symlink():
            raise ValueError('설치 대상이 링크입니다.')
        existing = None
        if target.exists():
            marker = target/MARKER
            if not marker.is_file():
                raise ValueError('같은 이름의 다른 폴더가 있습니다. 설치를 중단합니다.')
            existing = json.loads(marker.read_text(encoding='utf8'))
            if installed_files(target)!=existing:
                raise ValueError('기존 오버레이에 수동 변경이 있습니다. 해당 폴더를 보관한 후 다시 실행하세요.')
        if remove:
            if existing is not None:
                backup_dir=data/'DCM90s_Balance105_Backups';backup_dir.mkdir(exist_ok=True)
                target.rename(backup_dir/uuid.uuid4().hex)
            print('오버레이 해제 완료.');return
        package = verified_package()
        source = resolve_host(assets)
        steamapps = game.parent.parent
        libraries = steam_libraries() if os.name == 'nt' else []
        workdirs = {steamapps} | {library/'steamapps' for library in libraries}
        copies = list(assets.glob('*/DynamicCampaignMod.dll'))
        copies += [sa/'workshop/content/1286220/3813157776/DynamicCampaignMod.dll' for sa in workdirs]
        if not any(p.is_file() and fingerprint(p)==NATIVE_HASH for p in copies):
            raise ValueError('DCM 1.0.5 정식 DLL을 찾지 못했습니다. Steam 구독판 또는 로컬 DCM 설치 상태를 확인하세요.')
        delta = json.loads((HERE/'delta.json').read_text(encoding='utf8'))
        with tempfile.TemporaryDirectory(prefix=NAME+'_',dir=data) as tmp:
            stage=Path(tmp)/NAME
            stage.mkdir()
            for name in package:
                if name.startswith('payload/'):
                    shutil.copy2(HERE/name,stage/Path(name).name)
            applied, current, skipped = [], [], []
            for name,rule in delta.items():
                try:
                    raw = (source/name).read_bytes()
                except FileNotFoundError:
                    skipped.append(f'{name} — 원본 파일 없음')
                    continue
                try:
                    source_hash = canonical(raw)
                    fields = rule.get('known_sources',{}).get(source_hash,rule['fields'])
                    result = edit(raw,fields)
                except ValueError as error:
                    skipped.append(f'{name} — {error}')
                    continue
                if source_hash==rule['source'] and canonical(result)!=rule['result']:
                    raise ValueError(f'{name} — 기준본 결과 해시 검증 실패')
                if result==raw:
                    current.append(name)
                    continue
                path=stage/name
                path.parent.mkdir(exist_ok=True,parents=True)
                path.write_bytes(result)
                applied.append(name)
            summary = f'INI {len(delta)}개 중 적용 {len(applied)}, 기존 값이 목표와 일치 {len(current)}, 보류 {len(skipped)}'
            report = [summary, '', '[적용]', *applied, '', '[이미 적용됨]', *current,
                      '', '[보류 · 현재 설치 파일 우선]', *skipped]
            (stage/REPORT).write_text('\n'.join(report)+'\n', encoding='utf-8-sig')
            print(summary)
            if skipped:
                print('보류한 INI는 설치 폴더에 복사하지 않습니다. 세부 목록:',target/REPORT)
                for reason in skipped:
                    print('  ',reason)
            manifest=installed_files(stage)
            if existing==manifest:
                print('같은 버전이 이미 설치되어 있습니다.');return
            (stage/MARKER).write_text(json.dumps(manifest,indent=2),encoding='utf8')
            backup=None
            if existing is not None:
                backup_dir=data/'DCM90s_Balance105_Backups';backup_dir.mkdir(exist_ok=True)
                backup=backup_dir/uuid.uuid4().hex
                target.rename(backup)
            try:
                stage.rename(target)
            except BaseException:
                if backup is not None:backup.rename(target)
                raise
            print('설치 완료',target)
            print('게임 모드 메뉴에서 DCM90s_Balance105를 활성화하고 DCM유닛추가90s보다 위에 놓으세요.')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--game',type=Path)
    parser.add_argument('--remove',action='store_true')
    args=parser.parse_args()
    game=args.game
    if game is None:
        games=installed_games() if os.name=='nt' else []
        if len(games)==1:
            game=games[0]
        else:
            for candidate in games:print(candidate)
            game=Path(input('Sea Power.exe가 있는 폴더를 입력하세요\n').strip().strip('"'))
    install(game,args.remove)

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,KeyboardInterrupt,EOFError) as error:
        print('설치 중단',error,file=sys.stderr);sys.exit(1)
