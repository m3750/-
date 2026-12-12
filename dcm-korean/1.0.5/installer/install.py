"""Install the DCM Korean overlay from the extracted release folder."""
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

NAME = "DCM한글패치"
HERE = Path(__file__).resolve().parent

def fingerprint(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()

def valid_game(folder):
    return (folder / "Sea Power.exe").is_file() and (folder / "Sea Power_Data" / "StreamingAssets").is_dir()

def installed_games():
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
    games = [library / "steamapps" / "common" / "Sea Power" for library in libraries]
    return list(dict.fromkeys(game.resolve() for game in games if valid_game(game)))

@contextmanager
def install_lock(data):
    path = data / "DCM_Korean_install.lock"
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

def check_files(folder, manifest, exact=False):
    if exact and {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} != set(manifest):
        raise ValueError("압축을 푼 설치 파일 목록이 배포본과 다릅니다.")
    for name, expected in manifest.items():
        path = folder / name
        if not path.is_file() or fingerprint(path) != expected:
            raise ValueError(f"파일 검증 실패 ({name})")

def install(game):
    if not valid_game(game):
        raise ValueError("Sea Power.exe와 Sea Power_Data 폴더가 있는 게임 폴더를 선택해 주세요.")
    manifest = json.loads((HERE / "payload.sha256.json").read_text(encoding="utf-8"))
    source = HERE / NAME
    check_files(source, manifest, exact=True)
    data = game / "Sea Power_Data"
    target = data / "StreamingAssets" / NAME
    if target.resolve() == source.resolve():
        raise ValueError("다운로드 폴더에서 압축을 푼 뒤 실행해 주세요.")
    with install_lock(data):
        if target.exists():
            try:
                check_files(target, manifest)
            except ValueError:
                pass
            else:
                print("이미 같은 합본이 설치되어 있습니다.")
                return
        with tempfile.TemporaryDirectory(prefix="DCM_Korean_",dir=data) as temp:
            stage = Path(temp) / NAME
            if target.exists():
                shutil.copytree(target, stage)
            shutil.copytree(source, stage, dirs_exist_ok=True)
            check_files(stage, manifest)
            backup = None
            if target.exists():
                backups = data / "DCM_Korean_Backups"
                backups.mkdir(exist_ok=True)
                backup = backups / (datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:8])
                target.rename(backup)
            try:
                stage.rename(target)
            except BaseException:
                if backup is not None:
                    backup.rename(target)
                raise
            print("설치 완료", target)
            if backup is not None:
                print("이전 한글패치 백업", backup)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", type=Path)
    args = parser.parse_args()
    if args.game is not None:
        game = args.game
    else:
        found = installed_games() if os.name == "nt" else []
        if len(found) == 1:
            game = found[0]
        else:
            for game in found:
                print(game)
            game = Path(input("Sea Power 설치 폴더를 입력하세요\n").strip().strip('"'))
    print("설치 대상", game)
    install(game)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyboardInterrupt, EOFError) as error:
        print("설치 중단", error, file=sys.stderr)
        sys.exit(1)
