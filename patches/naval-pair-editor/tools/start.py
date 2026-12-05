import os
import sys
from pathlib import Path
from zipfile import BadZipFile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from locations import select
from repair import sha
from transaction import run


def main():
    action = sys.argv[1]
    if action not in ('apply', 'check', 'undo'):
        raise ValueError('설치ㆍ점검ㆍ복원 모드를 확인하세요.')
    mod = select(sys.argv[2] if len(sys.argv) > 2 else None)
    state = (Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'DCM90s/NavalPair01'
             / sha(str(mod).casefold().encode())[:18])
    print('DCM90s 설치 위치', mod)
    for message in run(action, mod, state):
        print(message)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, EOFError) as exc:
        print('처리 중단 ·', exc)
        sys.exit(1)
