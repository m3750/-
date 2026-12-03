import sys,hashlib,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
NAME='DCM90s_Group01-16_Review_Windows'
def package(runtime_zip,out):
    with zipfile.ZipFile(runtime_zip) as old,zipfile.ZipFile(out,'w') as z:
        def put(rel,b):
            info=zipfile.ZipInfo(NAME+'/'+rel,(2026,12,3,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,b)
        for n in sorted(old.namelist()):
            rel=n.partition('/')[2]
            if rel.startswith('runtime/') or rel in ('01_Run.cmd','02_Check.cmd','03_Undo.cmd'):
                put(rel,old.read(n))
        for p in sorted((HERE/'tools').iterdir()):
            if p.is_file() and p.suffix in ('.py','.zip'):put('tools/'+p.name,p.read_bytes())
        put('처음읽기.txt',(HERE/'처음읽기.txt').read_text().replace('\n','\r\n').encode('utf-8-sig'))
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert b'../tools' in z.read(NAME+'/runtime/python311._pth')
        for f,action in [('01_Run.cmd','apply'),('02_Check.cmd','check'),('03_Undo.cmd','undo')]:
            assert ('" '+action+' %*').encode() in z.read(NAME+'/'+f)
        assert z.read(NAME+'/runtime/python.exe').startswith(b'MZ')
        assert not any('PlotLabel.dll' in n or 'UnitUnlock.dll' in n for n in z.namelist())
    return hashlib.sha256(out.read_bytes()).hexdigest()
if __name__=='__main__':
    rt=Path(sys.argv[1]) if len(sys.argv)>1 else Path('evidence/DCM90s_v4.7.2_FleetFix.zip')
    out=Path(sys.argv[2]) if len(sys.argv)>2 else Path('/mnt/data')/(NAME+'.zip')
    print(out,package(rt,out),out.stat().st_size)
