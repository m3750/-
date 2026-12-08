import os
from pathlib import Path
import sys
from zipfile import BadZipFile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locations import select
from repair import sha
from transaction import run

def main():
    action=sys.argv[1]
    if action not in ('apply','check','undo','export'):raise ValueError('명령 확인 필요')
    mod=select(sys.argv[2] if len(sys.argv)>2 else None)
    if mod.name!='DCM_UnitUnlock_Kotlin':raise ValueError('DCM_UnitUnlock_Kotlin 폴더를 선택하세요.')
    home=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'DCM90s/Beta001'/sha(str(mod).casefold().encode())[:18]
    print('베타 Ver.0.03 티거급 수정판 · 설치 대상',mod,flush=True)
    if action=='export':
        from export_mod import export
        print('공유용 모드 2종',export(mod.parent,home,Path(__file__).resolve().parents[1]/'공유용'))
    else:
        rows=run(action,mod.parent,home)
        log=home/'최근_실행.txt'
        log.write_text('\n'.join(rows)+'\n','utf-8-sig')
        print(rows[0])
        if len(rows)>1:print('상세 결과',log)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,EOFError,BadZipFile) as exc:
        print('작업 중단 ·',exc)
        sys.exit(1)
