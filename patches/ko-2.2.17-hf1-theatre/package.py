"""Package the Korean 2.2.17 theatre hotfix using the published drop-in as input."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = 'DCM한글패치/'
DLL = ROOT + 'SONSSAM_DCM_Korean.dll'
BASE_DLL = '54d7231bbd868ca276e2626a893c8a78bca7833b71b8ea611894e195efd388ec'
FIX = 'theatre-orders.1'
GUIDE = """DCM 한글패치 2.2.17 · 전구사령관 작전 선택 수정 1판

설치
Sea Power를 종료한 뒤 압축을 풀어 DCM한글패치 폴더를
Sea Power_Data\\StreamingAssets에 복사하고 같은 이름의 파일을 덮어씁니다.
기존 한글패치를 사용하던 경우 같은 폴더를 선택합니다.
Steam 모드 목록에서 DCM한글패치를 활성화한 뒤 게임을 다시 실행합니다.
실행 파일이나 설치 스크립트는 필요하지 않습니다.

적용 대상
Dynamic Campaign Mod 1.0.4와 한글패치. DCM90s 함선 추가 패치와 함께 사용할 수 있습니다.
해군사령부 작전 카드를 선택하면 작전 단계와 기한 연장을 표시하고, 수락 버튼으로 선택한 작전을 시작합니다.
기한 연장 시간은 표시할 때 한글로 바꿉니다. 기존 세이브로 계속 플레이할 수 있습니다.
원복할 때는 기존 한글패치 2.2.17의 DCM한글패치 폴더를 같은 곳에 덮어씁니다.

검증 범위
전구사령관 설정의 시험용 작전 제안 세 개로 아군 진영 두 가지, 작전 단계 수 두 가지, 카드 위치 세 가지를 검사했습니다.
게임의 실제 관리 코드로 기존 한글판에서 12회 모두 선택 오류를 재현했고, 이번 수정본에서는 12회 모두 선택한 작전만 수락됐습니다.
화면 그리기와 Windows 마우스 입력은 이 시험에 포함되지 않습니다. 이 묶음의 수정 대상은 작전 선택 한글패치입니다.
"""

def manifest_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')

def package(source, fixed, dest):
    with ZipFile(source) as archive:
        files = {n: archive.read(n) for n in archive.namelist() if not n.endswith('/')}
    if sha256(files[DLL]).hexdigest() != BASE_DLL:
        raise ValueError('Expected the published Korean 2.2.17 DLL')
    files[DLL] = fixed.read_bytes()
    info = ROOT + '_info.ini'
    files[info] = files[info].replace('한글패치 2.2.17 ·'.encode(), '한글패치 2.2.17 HF1 (전구사령관 작전 선택 수정) ·'.encode())
    files[ROOT + '설치안내.txt'] = GUIDE.replace('\n', '\r\n').encode('utf-8-sig')
    meta_name = ROOT + 'PCH_LOCAL_MOD.json'
    meta = json.loads(files[meta_name])
    meta['hotfix'] = FIX
    files[meta_name] = manifest_bytes(meta)
    manifest_name = ROOT + 'PACKAGE_MANIFEST.json'
    manifest = json.loads(files[manifest_name])
    manifest['hotfix'] = FIX
    for row in manifest['files']:
        raw = files[ROOT + row['path']]
        row.update(size=len(raw), sha256=sha256(raw).hexdigest())
    files[manifest_name] = manifest_bytes(manifest)
    with ZipFile(dest, 'w', compression=ZIP_DEFLATED) as out:
        for name, raw in files.items():
            out.writestr(name, raw)
    with ZipFile(dest) as out:
        assert out.testzip() is None
        assert set(out.namelist()) == set(files)
        for row in manifest['files']:
            assert sha256(out.read(ROOT + row['path'])).hexdigest() == row['sha256']

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('source', 'fixed', 'dest'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    package(args.source, args.fixed, args.dest)
