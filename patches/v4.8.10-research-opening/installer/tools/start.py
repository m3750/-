import os
from pathlib import Path
import sys
from zipfile import BadZipFile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locations import select
from repair import sha
from transaction import run


def main():
    action = sys.argv[1]
    if action not in ('check','apply','undo','export'):
        raise ValueError('설치, 점검 또는 복원 명령을 선택하세요.')
    mod = select(sys.argv[2] if len(sys.argv)>2 else None)
    home = Path(os.environ.get('LOCALAPPDATA', Path.home()))/'DCM90s/ResearchOpening4810'/sha(str(mod).casefold().encode())[:18]
    print('설치 대상',mod)
    if action=='export':
        from export_mod import export
        print('공유용 전체본',export(mod,home,Path(__file__).resolve().parents[1]/'공유용'))
    else:
        for line in run(action,mod,home):print(line)


if __name__ == '__main__':
    try: main()
    except (OSError,ValueError,KeyError,EOFError,BadZipFile) as exc:
        print('작업 중단 ·',exc)
        sys.exit(1)
