import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locations import select
from repair import sha
from transaction import run

def main():
    mode=sys.argv[1]
    if mode not in ('check','apply','undo'):
        raise ValueError('지원하지 않는 실행 방식입니다.')
    assets=select(sys.argv[2] if len(sys.argv)>2 else None).parent
    state=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'DCM90s'/'JointKorean484'/sha(str(assets).casefold().encode())[:18]
    print('로컬 모드 경로',assets)
    for line in run(mode,assets,state):
        print(line)

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,EOFError,KeyError) as e:
        print('중단 ·',e)
        sys.exit(1)
