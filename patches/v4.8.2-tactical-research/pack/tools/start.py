import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from repair import sha,REPORT
import csv
from locations import select
from transaction import run


def main():
    action = sys.argv[1]
    if action not in ('apply', 'check', 'undo'):
        raise ValueError('실행 모드를 확인하세요.')
    mod = select(sys.argv[2] if len(sys.argv) > 2 else None)
    state = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'DCM90s/TacticalResearch482' / sha(str(mod).casefold().encode())[:18]
    print('로컬 모드', mod)
    for result in run(action, mod, state):
        print(result)
    if REPORT:
        report=Path(__file__).resolve().parent.parent/'Preview_Audit.csv'
        with report.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['등록 ID','원본 ID','미리보기 출처','선택 파일']);w.writerows(REPORT)
        print('미리보기 점검표',report)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, EOFError) as error:
        print('처리 중단 ·', error)
        sys.exit(1)
