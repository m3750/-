import os
import stat
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from repair import assemble
from transaction import close_game, locked

def export(mod, home, output):
    close_game()
    home.mkdir(parents=True,exist_ok=True)
    output=Path(output).resolve()
    with locked(home/'install.lock'):
        changes,_,_=assemble(mod)
        if changes:
            raise ValueError('01_Install.cmd로 패치를 적용한 뒤 공유본을 만드세요.')
        ko=mod.parent/'DCM한글패치'
        if not (ko/'SONSSAM_DCM_Korean.dll').is_file():
            raise ValueError('같은 StreamingAssets 폴더에 DCM한글패치가 필요합니다. 설치 후 다시 실행하세요.')
        roots=[mod,ko]
        if any(output.is_relative_to(r.resolve()) for r in roots):
            raise ValueError('패치 도구는 게임 모드 폴더 밖에서 실행하세요.')
        output.mkdir(parents=True,exist_ok=True)
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        name=output/('DCM90s_4.8.10_Full_KO_'+stamp+'.zip')
        with tempfile.NamedTemporaryFile(dir=output,suffix='.part',delete=False) as f:
            tmp=Path(f.name)
        try:
            with ZipFile(tmp,'w',ZIP_DEFLATED,compresslevel=4,allowZip64=True) as z:
                for r in roots:
                    for p in sorted(r.rglob('*')):
                        if p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024):
                            raise ValueError('외부 링크가 있는 파일을 확인하세요 · '+str(p))
                        if p.is_file():
                            before=p.stat()
                            z.write(p, (Path(r.name)/p.relative_to(r)).as_posix())
                            after=p.stat()
                            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
                                raise ValueError('압축 중 파일이 변경되었습니다 · '+str(p))
            with ZipFile(tmp) as z:
                bad=z.testzip()
                if bad:raise ValueError('압축 검사 실패 · '+bad)
            os.replace(tmp,name)
        finally:
            tmp.unlink(missing_ok=True)
        return name
