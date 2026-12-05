"""Make a self-contained Windows installer using the project's embedded Python."""
import json,sys,zipfile
from pathlib import Path

def build(project,previous,out):
    project=Path(project)
    photos=json.loads((project/'tools/photos.json').read_bytes())
    credit=['DCM90s 4.8.7 미리보기 사진 출처','','게임과 기존 모드 이미지의 제작자 표기는 각 원본 모드에서 확인할 수 있습니다.',
            '아래 공개 자료는 원본 비율로 축소해 PNG로 변환했습니다. 각 사진에는 아래에 표기한 라이선스가 적용됩니다.','']
    for k,v in photos.items():
        credit.extend([k+' — '+v['credit'],v['license'],v['page'],'PNG SHA-256 '+v['hash'],''])
    (project/'tools/credits.txt').write_text('\n'.join(credit),encoding='utf-8-sig')
    with zipfile.ZipFile(previous) as src, zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as dst:
        for p in sorted(project.rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:continue
            dst.write(p,'DCM90s_4.8.7/'+p.relative_to(project).as_posix())
        for n in src.namelist():
            if n.startswith('DCM90s_v4.8.0/runtime/') and not n.endswith('/'):
                dst.writestr(n.replace('DCM90s_v4.8.0/','DCM90s_4.8.7/',1),src.read(n))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert not any('..' in Path(n).parts for n in z.namelist())
        assert 'DCM90s_4.8.7/runtime/python.exe' in z.namelist()
if __name__=='__main__':build(*sys.argv[1:])
