import json
from pathlib import Path
from delta import expand,sha
from profiles import plan
from prowler import plan_prowler
HERE=Path(__file__).resolve().parent
REPORT=[]
def assemble(mod):
    changes,expected={},{}
    def put(rel,data):
        key=Path(rel).as_posix()
        dest=mod/rel
        old=sha(dest) if dest.is_file() else None
        if old!=sha(data):
            changes[key]=data;expected[key]=old
    dll='SeaPower.UnitUnlock.dll'
    host=mod/dll
    builds=json.loads((HERE/'hosts.json').read_bytes())
    digest=sha(host) if host.is_file() else ''
    if digest in builds:
        new=expand(host.read_bytes(),HERE/'delta'/(digest+'.dz'))
        if sha(new)!=builds[digest]:raise ValueError('오프닝 모듈 검증 실패')
        put(dll,new)
        notes=['오프닝 · 키 한 번으로 건너뛰기 적용 대상']
    elif digest in builds.values():
        notes=['오프닝 · 키 한 번으로 건너뛰기 적용 상태']
    else:
        notes=['오프닝은 추가 확인 필요 · 지원 목록에 없는 DLL · '+(digest or '파일 없음')]
    rows,counts=plan(mod,put)
    put('DCM90s_profile_credits_487.txt',HERE/'credits.txt')
    REPORT[:]=rows
    notes += [f'미리보기 {len(rows)}개 ID · 유지 {counts["유지"]} · 연결 대상 {counts["연결"]} · 게임 내 확인 필요 {counts["추가 확인"]}']
    ecm_changes, ecm_expected, ecm_notes = plan_prowler(mod)
    changes.update(ecm_changes)
    expected.update(ecm_expected)
    notes.extend(ecm_notes)
    return changes,notes,expected
