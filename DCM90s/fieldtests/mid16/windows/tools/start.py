import csv,io,os,sys,tempfile,zipfile
from pathlib import Path
from locations import select
from repair import HERE,registry,sha,read_manifest
from transaction import run,target

def make_report(mod,lines,out):
    out.mkdir(parents=True,exist_ok=True)
    buf=io.StringIO(newline='')
    writer=csv.writer(buf)
    writer.writerow(['그룹','순번','설치ID','등록','본체 경로','본체 대조','변형·편대 경로','변형·편대 대조'])
    index=registry((mod/'dcm90_registry.tsv').read_bytes())[1]
    units=read_manifest()['units']
    for i,(unit,body,side) in enumerate(units,1):
        rows=index.get(unit,[])
        status='등록' if len(rows)==1 else ('중복' if rows else '미등록')
        def inspect(p,column):
            f=target(mod,p)
            if not f.is_file():return '파일 없음'
            if len(rows)!=1:return '파일 있음 · 등록 대조 대기'
            return '일치' if sha(f).casefold()==rows[0][1][column].casefold() else '등록 지문과 다름'
        writer.writerow([(i-1)//50+1,i,unit,status,body,inspect(body,8),side,inspect(side,9)])
    fd,temp=tempfile.mkstemp(dir=out,suffix='.tmp')
    os.close(fd)
    final=out/'DCM90s_Group16_Result.zip'
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('점검결과.txt',('\r\n'.join(lines)+'\r\n').encode('utf-8-sig'))
            z.writestr('유닛800_설치대조.csv',buf.getvalue().encode('utf-8-sig'))
        os.replace(temp,final)
    finally:Path(temp).unlink(missing_ok=True)
    return final

def main(args):
    if not args or args[0] not in ('apply','check','undo'):
        raise ValueError('01_Run, 02_Check, 03_Undo 중 하나를 실행하세요.')
    action=args[0]
    mod=select(args[1] if len(args)>1 else None)
    home=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'DCM90s/Group16Review'/sha(str(mod).casefold().encode())[:18]
    print('대상 폴더',mod,flush=True)
    result=run(action,mod,home)
    print(result[0],flush=True)
    if action=='undo':return
    if action=='apply':
        post=run('check',mod,home)
        lines=['[적용 기록]',*result,'','[적용 후 현재 상태]',*post]
    else:
        post=result
        lines=['[현재 상태]',*post]
    print('현재 확인 필요',sum(row.startswith('확인 필요') for row in post),'건')
    try:path=make_report(mod,lines,HERE.parent)
    except PermissionError:path=make_report(mod,lines,home)
    print('결과 ZIP',path)

if __name__=='__main__':
    try:main(sys.argv[1:])
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as err:
        print('실행 중단 ·',err)
        sys.exit(1)
