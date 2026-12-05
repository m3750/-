import os,re
from pathlib import Path

def steam():
    roots=[]
    def add(s):
        if s and Path(s).is_dir() and Path(s) not in roots:roots.append(Path(s))
    if os.name=='nt':
        import winreg
        for h,key,name in [(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam','SteamPath'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Valve\Steam','InstallPath')]:
            try:
                with winreg.OpenKey(h,key) as k:add(winreg.QueryValueEx(k,name)[0])
            except OSError:pass
    for env in ('ProgramFiles(x86)','ProgramFiles'):
        if os.environ.get(env):add(Path(os.environ[env])/'Steam')
    for r in roots[:]:
        vdf=r/'steamapps/libraryfolders.vdf'
        if vdf.is_file():
            for s in re.findall(r'"path"\s*"([^"]+)"',vdf.read_text('utf-8-sig',errors='replace')):add(s.replace('\\\\','\\'))
    return roots

def valid(p):
    return (p/'dcm90_registry.tsv').is_file() and (p/'vessels').is_dir() and (p/'dcm90_registry.tsv').read_bytes()[:50].lstrip(b'\xef\xbb\xbf').startswith(b'DCM90-ROSTER-1')
def select(value=None):
    def resolve(p):
        for q in [p,p/'DCM_UnitUnlock_Kotlin',p/'Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin']:
            if valid(q):return q.resolve()
    if value:
        p=resolve(Path(value.strip().strip('"')))
        if p:return p
        raise ValueError('선택 경로의 DCM90s 등록표와 유닛 폴더를 찾을 수 없습니다.')
    choices=[]
    for r in steam():
        common=r/'steamapps/common'
        if common.is_dir():
            for g in common.iterdir():
                p=resolve(g)
                if p and p not in choices:choices.append(p)
    if len(choices)==1:return choices[0]
    for i,p in enumerate(choices,1):print(i,p)
    v=input('설치 번호 또는 Sea Power 게임/로컬 모드 폴더의 전체 경로를 붙여넣으세요.\n> ').strip()
    if v.isdigit() and 1<=int(v)<=len(choices):return choices[int(v)-1]
    if not v:raise ValueError('설치 경로를 입력하지 않았습니다.')
    return select(v)
