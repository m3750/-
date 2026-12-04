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


DLL = "SONSSAM_DCM_Korean.dll"

def candidates(path):
    path = path.expanduser()
    if (path / DLL).is_file():
        return [path.resolve()]
    if (path / "dcm90_registry.tsv").is_file():
        path = path.parent
    assets = path / "Sea Power_Data" / "StreamingAssets"
    if assets.is_dir():
        path = assets
    canonical = path / "DCM한글패치"
    if (canonical / DLL).is_file():
        return [canonical.resolve()]
    return sorted({dll.parent.resolve() for dll in path.glob("*/" + DLL) if dll.is_file()})

def select(value=None):
    if value:
        matches = candidates(Path(value.strip().strip('"')))
        if len(matches) == 1:
            return matches[0]
        raise ValueError("한글패치 DLL이 있는 로컬 모드 폴더 한 곳을 지정하세요.")
    matches = []
    for root in steam():
        common = root / "steamapps" / "common"
        if not common.is_dir():
            continue
        for game in common.iterdir():
            if (game / "Sea Power_Data" / "StreamingAssets").is_dir():
                matches.extend(candidates(game))
    matches = sorted(set(matches))
    if len(matches) == 1:
        return matches[0]
    for index, path in enumerate(matches, 1):
        print(index, path)
    value = input("번호 또는 Sea Power 게임/한글패치 폴더의 전체 경로를 입력하세요.\n> ").strip()
    if value.isdigit() and 1 <= int(value) <= len(matches):
        return matches[int(value) - 1]
    if not value:
        raise ValueError("경로를 입력하지 않았습니다.")
    return select(value)
