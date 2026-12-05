from datetime import datetime
from pathlib import Path
import os
import shutil
import tempfile
from zipfile import ZipFile,ZIP_DEFLATED
from repair import external,verify_receipt,MOD,KO
from transaction import close_game,locked

def write_mod(root,path):
    with ZipFile(path,'w',ZIP_DEFLATED,compresslevel=4,allowZip64=True) as z:
        for base,dirs,files in os.walk(root):
            base=Path(base)
            for name in dirs+files:
                if external(base/name):raise ValueError('외부 연결 파일을 확인하세요 · '+str(base/name))
            for name in sorted(files):
                item=base/name
                prior=item.stat()
                z.write(item,item.relative_to(root.parent).as_posix())
                later=item.stat()
                if (prior.st_size,prior.st_mtime_ns)!=(later.st_size,later.st_mtime_ns):
                    raise ValueError('압축 중 파일 변경 · '+str(item))
    with ZipFile(path) as z:
        bad=z.testzip()
        if bad:raise ValueError('압축 검사 실패 · '+bad)

def export(assets,home,output):
    close_game()
    output=Path(output).resolve()
    if any(output.is_relative_to((assets/name).resolve()) for name in (MOD,KO)):
        raise ValueError('설치 도구는 게임 모드 폴더 밖에서 실행하세요.')
    home.mkdir(parents=True,exist_ok=True)
    output.mkdir(parents=True,exist_ok=True)
    with locked(home/'install.lock'):
        if not verify_receipt(assets):raise ValueError('01_Install.cmd를 먼저 실행한 뒤 공유본을 만드세요.')
        stage=Path(tempfile.mkdtemp(dir=output,prefix='.beta-'))
        try:
            for mod,label in ((MOD,'DCM90s_전체본'),(KO,'DCM_한글패치')):
                write_mod(assets/mod,stage/(label+'_베타Ver.0.01.zip'))
            if not verify_receipt(assets):raise ValueError('압축 중 설치 파일이 바뀌었습니다. 다시 실행하세요.')
            dest=output/datetime.now().strftime('베타Ver.0.01_%Y%m%d_%H%M%S_%f')
            stage.rename(dest)
            return dest
        finally:
            if stage.exists():shutil.rmtree(stage)
