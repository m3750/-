"""DCM90s campaign repair pack. All game writes pass through one undo journal."""
import shutil,contextlib,json,os,sys,tempfile,hashlib,subprocess
from pathlib import Path,PurePosixPath
from repair import assemble,sha
from locations import select

def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.dcm452-')
    try:
        with os.fdopen(fd,'wb') as f:
            
            if isinstance(data,Path):
                with data.open('rb') as src:shutil.copyfileobj(src,f,1024*1024)
            else:f.write(data)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

@contextlib.contextmanager
def locked(path):
    with path.open('a+b') as f:
        f.seek(0,os.SEEK_END)
        if f.tell()==0: f.write(b'0'); f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def target(root,rel):
    parts=PurePosixPath(rel).parts
    if not parts or PurePosixPath(rel).is_absolute() or any(':' in p or '\\' in p or p in ('..','.') for p in parts):raise ValueError('잘못된 상대 경로 '+rel)
    p=root.joinpath(*parts)
    if not p.resolve().is_relative_to(root.resolve()):raise ValueError('모드 폴더 외부 경로 '+rel)
    return p

def digest(p):
    if not p.exists():return None
    if not p.is_file():raise ValueError('파일과 폴더 충돌 '+str(p))
    return sha(p)

def close_game():
    if os.name!='nt':return
    import csv,io
    raw=subprocess.run(['tasklist','/fo','csv','/nh'],capture_output=True,check=True).stdout.decode('mbcs',errors='replace')
    if any(row and row[0].lower() in ('sea power.exe','seapower.exe') for row in csv.reader(io.StringIO(raw))):
        raise ValueError('Sea Power를 종료한 뒤 다시 실행하세요.')

def run(action,mod,home):
    home.mkdir(parents=True,exist_ok=True)
    with locked(home/'install.lock'), tempfile.TemporaryDirectory(prefix='.dcm-beta-',dir=mod.parent) as scratch:
        statefile=home/'state.json'
        s=json.loads(statefile.read_text('utf8')) if statefile.exists() else {'mode':'ready','files':{},'pending':{}}
        def save():atomic(statefile,json.dumps(s,ensure_ascii=False,indent=1).encode())
        def blob(d):return home/'objects'/d
        def store(data):
            d=sha(data)
            if digest(blob(d))!=d:
                atomic(blob(d),data)
                if digest(blob(d))!=d:raise ValueError("복사 중 원본 변경")
            return d
        def replay(rows,backwards=False):
            # Inspect every destination and saved input before the first game write.
            todo=[]
            for rel,(old,new) in rows.items():
                if backwards:old,new=new,old
                p=target(mod,rel);now=digest(p)
                if now==new:continue
                if now!=old:raise ValueError('다른 수정본을 발견해 보존했습니다. '+str(p))
                if new is not None and digest(blob(new))!=new:raise ValueError('백업 또는 패치 자료 손상 '+rel)
                todo.append((p,old,new))
            for p,old,new in todo:
                if digest(p)!=old:raise ValueError('적용 직전 파일이 바뀌었습니다 · '+str(p))
                if new is None:p.unlink(missing_ok=True)
                else:atomic(p,blob(new))
            return len(todo)
        def finish_apply():
            n=replay(s['pending'])
            for k,(old,new) in s['pending'].items():
                base=s['files'].get(k,[old,None])[0]
                s['files'][k]=[base,new]
            s.update(mode='ready',pending={});save()
            return n
        if action!='check':close_game()
        if s['mode']=='undoing':
            if action=='check':raise ValueError('복원 중단 기록이 있습니다. 03_Undo.cmd로 이어서 복원하세요.')
            replay(s['files'],True)
            s={'mode':'ready','files':{},'pending':{}};save()
            if action=='undo':return ['중단됐던 복원 완료']
        if s['mode']=='applying':
            if action=='check':raise ValueError('설치 중단 기록이 있습니다. 적용 또는 복원을 다시 실행하세요.')
            if action=='undo':
                replay(s['pending'],True);s.update(mode='ready',pending={});save()
            else:finish_apply()
        if action=='undo':
            s['mode']='undoing';save()
            n=replay(s['files'],True)
            s={'mode':'ready','files':{},'pending':{}};save()
            return [f'복원 완료 · 파일 {n}개']
        changes,notes,expected=assemble(mod,Path(scratch))
        changed_since=[k for k,(_,new) in s['files'].items() if digest(target(mod,k))!=new]
        if changed_since:notes.extend('설치 이후 달라진 파일 · '+k for k in changed_since)
        if action=='check':
            return [f'추가로 적용할 파일 {len(changes)}개 · 설치 기록 {len(s["files"])}개',*notes,*('적용 가능 · '+r for r in changes)]
        if set(changed_since)&changes.keys():raise ValueError('이후 사용자가 수정한 파일을 보존했습니다. '+', '.join(sorted(set(changed_since)&changes.keys())))
        if not changes:return ['이번 실행에서 변경할 파일 0개',*notes]
        pending={}
        for rel,data in changes.items():
            p=target(mod,rel);old=store(p) if p.is_file() else None
            if old!=expected[rel]:raise ValueError('검사 후 변경된 파일을 보존했습니다 · '+rel)
            pending[rel]=[old,store(data) if data is not None else None]
        s.update(mode='applying',pending=pending);save()
        n=finish_apply()
        return [f'적용 완료 · 파일 {n}개',*notes,*('적용 · '+r for r in changes)]

