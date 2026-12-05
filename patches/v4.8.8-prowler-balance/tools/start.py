import csv
import io
import os
import sys
from pathlib import Path
from zipfile import BadZipFile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from locations import select
from repair import REPORT, sha
from transaction import atomic, run


def main():
    action = sys.argv[1]
    if action not in ('apply', 'check', 'undo'):
        raise ValueError('설치ㆍ점검ㆍ복원 모드를 확인하세요.')
    mod = select(sys.argv[2] if len(sys.argv) > 2 else None)
    state = (Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'DCM90s/OpeningProfilesProwler488'
             / sha(str(mod).casefold().encode())[:18])
    print('DCM90s 설치 위치', mod)
    messages = run(action, mod, state)
    if REPORT:
        out = io.StringIO(newline="")
        writer = csv.writer(out)
        writer.writerow(["유닛 ID", "원본 ID", "점검 시 상태", "처리", "이미지 출처"])
        writer.writerows(REPORT)
        target = state / ("preview_" + action + ".csv")
        atomic(target, out.getvalue().encode("utf-8-sig"))
        print("전체 점검표", target)
    for message in messages:
        print(message)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, EOFError) as exc:
        print('처리 중단 ·', exc)
        sys.exit(1)
