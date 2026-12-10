"""Build the HF2 drop-in and its cumulative 90s companion from verified release ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from fit_resources import import_translation

SRC = Path(__file__).resolve().parent
KO = 'DCM한글패치/'
ROOT = 'DCM90s_Beta_0.03/'
DLL = 'SONSSAM_DCM_Korean.dll'
HF1 = 'f0405844d9a53bf3a3ee66792537e9b0b148ee730c54b3f059c0516977f7d4e1'
BETA = 'efb63507c1aec7587f20e63724576d694c160f3901e7aa24ee28d2f36f5735b0'
MUSE = 'ec6c9d8a4b763cd8519cc8b39c9ccc126d84d0b43023f2e3f8f8649d612d5a61'
DROP = 'DCM_Korean_2.2.17_HF2.zip'
PACK = 'DCM90s_Beta_Ver.0.03_Korean_HF2.zip'
STANDALONE_GUIDE = 'DCM 한글패치 2.2.17 HF2 · 뮤즈 번역 보완\n\n설치\n일반 DCM 한글패치 이용자는 Sea Power를 종료한 뒤 ZIP 안의 DCM한글패치 폴더를 Sea Power_Data\\StreamingAssets에 복사합니다. 이전 한글패치는 먼저 게임 밖에 백업하고 같은 위치의 파일 5개를 덮어씁니다. 모드 목록에서 DCM한글패치를 활성화하고 게임을 시작합니다. 이전 HF1을 먼저 설치할 필요가 없습니다.\nDCM90s 베타 누적 설치기를 쓰는 경우 DCM90s_Beta_Ver.0.03_Korean_HF2.zip을 게임 밖의 새 폴더에 풀고 01_Install.cmd를 실행하세요. 02_Check.cmd로 설치 기록을 확인할 수 있습니다. 이 방식으로 설치하면 한글패치와 설치 기록이 함께 갱신됩니다. 이미 누적판으로 설치한 사용자는 같은 설치기의 03_Undo.cmd로 처음 누적 설치 전 상태로 복원할 수 있습니다.\n\n변경 내용\n뮤즈의 번역값을 기존 HF1 DLL의 번역 리소스에 통합했습니다. 이 방식은 Windows DLL 시작 주소와 HF1의 실행 코드를 보존합니다. 지도와 보고서의 거리 단위를 해리로 통일하고, 일부 날짜를 연·월·일 순으로 표시합니다. BACK은 뒤로, 숙련도 Green은 신병으로 표시합니다. 튜토리얼 제목과 타격 무장, 카이로-수에즈 도로 등 번역을 보완했습니다.\n전구사령관 작전 카드 선택을 수정한 HF1을 포함합니다. 지원 빌드와 플러그인 식별자는 HF1과 같습니다. 이번 변경분의 비교 기준은 DCM 1.0.4용 한글패치 2.2.17 HF1입니다.\n승패 문구 일부에서 사용하는 {besides}는 기존 치환값을 사용합니다. Windows 게임 화면에서의 날짜·거리 표기와 작전 선택 확인은 별도로 필요합니다.\n'
MUSE_MANIFEST_SHA = '1389aeec4ed01a89902e4c51c1d298fc256f0dfb9f06d5c8e0a9465b7e4e2da9'

def digest(data):
    if isinstance(data, Path):
        with data.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    return hashlib.sha256(data).hexdigest()

def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode()

def windows_text(value):
    return value.replace('\r\n','\n').replace('\n','\r\n').encode('utf-8-sig')

def replace_once(text, original, replacement):
    if text.count(original) != 1:
        raise ValueError('배포본의 기준 문구가 일치하지 않습니다 · '+original)
    return text.replace(original,replacement)

def entry(name):
    info = ZipInfo(name, (2026,12,11,0,0,0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    return info

def make_drop(base, output, muse_dll):
    with ZipFile(base) as z:
        old = {n[len(KO):]:z.read(n) for n in z.namelist() if n.startswith(KO) and not n.endswith('/')}
    files = dict(old)
    files[DLL] = muse_dll.read_bytes()
    if digest(files[DLL]) != MUSE:
        raise ValueError('뮤즈 번역 적용본 지문이 다릅니다.')
    files[DLL] = import_translation(old[DLL],files[DLL])
    manifest = json.loads(old['PACKAGE_MANIFEST.json'])
    config = json.loads(old['PCH_LOCAL_MOD.json'])
    for item in (config,manifest):
        item.update(hotfix='translation.2',previous_hotfix='theatre-orders.1',package_version='2.2.17 HF2')
    files['PCH_LOCAL_MOD.json'] = json_bytes(config)
    files['_info.ini'] = windows_text(old['_info.ini'].decode('utf-8-sig').replace('HF1 (전구사령관 작전 선택 수정)','HF2 (뮤즈 번역 보완 · 전구사령관 작전 선택 수정 포함)'))
    files['설치안내.txt'] = windows_text(STANDALONE_GUIDE)
    for row in manifest['files']:
        data = files[row['path']]
        row.update(size=len(data),sha256=digest(data))
    files['PACKAGE_MANIFEST.json'] = json_bytes(manifest)
    with ZipFile(output,'w') as z:
        for key,data in sorted(files.items()):
            z.writestr(entry(KO+key),data)
    variants = {}
    for key,data in files.items():
        accepted = {digest(data), digest(old[key])}
        if key == DLL:
            accepted.add(MUSE)
        if key == 'PACKAGE_MANIFEST.json':
            accepted.add(MUSE_MANIFEST_SHA)
        variants[KO+key] = {'hf2':digest(data),'known':sorted(accepted)}
    return variants

def upgrade_scripts(repair, tx):
    repair = replace_once(repair,'from core import sha, target',
        'from core import sha, target\nfrom korean_hf2 import fingerprints, official_transition, read_payload')
    repair = replace_once(repair,'def verify_beta001_receipt(assets):','def verify_beta001_receipt(assets, allow_published_korean=False):')
    repair = replace_once(repair,'            if not p.is_file() or sha(p)!=h:return False',
        '''            if not p.is_file():return False
            actual = sha(p)
            if actual != h and not (allow_published_korean and key.startswith(KO+'/') and official_transition(key,h,actual)):
                return False''')
    repair = replace_once(repair,'if verify_beta001_receipt(assets):return {},','if verify_beta001_receipt(assets, allow_published_korean=True):return {},')
    repair = replace_once(repair,"and record.get('hotfix') == 'tiger-start'",
        "and record.get('hotfix') == 'tiger-start'\n            and all(record['files'].get(k)==v['hf2'] for k,v in fingerprints().items())")
    repair = replace_once(repair,"    mod_host=MOD+'/'+HOST",
        "    for key, data in read_payload().items():\n        put(key, data)\n    mod_host=MOD+'/'+HOST")
    tx = replace_once(tx, 'from repair import assemble,sha','from repair import assemble,sha\nfrom korean_hf2 import adopt_official_files')
    tx = replace_once(tx,"        if changed_since:notes.extend",
        "        adopted = set(adopt_official_files(mod,changes,expected,s['files'],changed_since))\n        changed_since = [k for k in changed_since if k not in adopted]\n        if changed_since:notes.extend")
    return repair,tx

def build(hf1,beta,out,muse_dll):
    if digest(hf1)!=HF1 or digest(beta)!=BETA:
        raise ValueError('기준 HF1 또는 베타 0.03 ZIP 지문이 다릅니다.')
    out.mkdir(parents=True,exist_ok=True)
    drop = out/DROP
    accepted = make_drop(hf1,drop,muse_dll)
    with ZipFile(beta) as old, ZipFile(out/PACK, 'w') as new:
        tools = ROOT+'tools/'
        repair,tx = upgrade_scripts(*(old.read(tools+name).decode('utf8') for name in ('repair.py','transaction.py')))
        notes = old.read(ROOT+'사용법.txt').decode('utf-8-sig')
        notes = '한글패치 2.2.17 HF2 포함판\n게임을 종료하고 이 묶음의 01_Install.cmd를 실행한 뒤 02_Check.cmd에서 추가 적용 0개를 확인하세요.\n\n'+notes
        changes = {tools+'repair.py':repair.encode(),tools+'transaction.py':tx.encode(),
                   tools+'korean.zip':drop.read_bytes(), ROOT+'사용법.txt':windows_text(notes)}
        for info in old.infolist():
            data = changes.get(info.filename)
            new.writestr(info,old.read(info) if data is None else data)
        new.writestr(entry(tools+'korean_hf2.py'),(SRC/'korean_hf2.py').read_bytes())
        new.writestr(entry(tools+'korean_hf2.json'),json_bytes(accepted))
    return drop,out/PACK

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('hf1','beta','output'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--muse-dll',type=Path,required=True,help='뮤즈 원본 7z에서 추출한 한글 DLL')
    args = parser.parse_args()
    for file in build(args.hf1,args.beta,args.output,args.muse_dll):
        print(digest(file),file)
