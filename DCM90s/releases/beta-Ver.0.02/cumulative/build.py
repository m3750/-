"""Rebuild Beta 0.02 using the complete, verified Beta 0.01 user distribution."""
import argparse
import hashlib
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = 'ec376f8e1136a5939ba1e8e9b862133b6100af6bacf85d88068ee0f49eac33aa'
PLUGIN = '7f40de15020fe88182277d40fe155675ebbd837c279add2767a71cd2361d0685'
OLD_ROOT = 'DCM90s_Beta_0.01/'
NEW_ROOT = 'DCM90s_Beta_0.02/'
OUTPUT = 'DCM90s_베타_Ver.0.02_누적패치.zip'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def update(old, before, after):
    if old.count(before) != 1:
        raise ValueError('Unexpected installer source: ' + before)
    return old.replace(before, after)


def overrides(upstream, plugin):
    def read(rel):
        return upstream.read(OLD_ROOT + rel).decode('utf-8')

    repair = read('tools/repair.py')
    repair = update(repair, 'def verify_receipt(assets):', 'def verify_beta001_receipt(assets):')
    repair = update(repair, 'def assemble(assets,scratch):', 'def assemble_beta001(assets,scratch):')
    repair = update(repair, 'if verify_receipt(assets):', 'if verify_beta001_receipt(assets):')
    repair += '\n\n' + Path(__file__).with_name('cumulative_logic.py').read_text(encoding='utf-8')
    start = update(read('tools/start.py'), '베타Ver.0.01 · 설치 대상', '베타 Ver.0.02 누적패치 · 설치 대상')
    export = read('tools/export_mod.py').replace('베타Ver.0.01', '베타Ver.0.02')
    guide = read('사용법.txt').replace('베타Ver.0.01','베타Ver.0.02')
    guide = update(guide,'기존 90s 이용자','기존 90s 이용자\n베타 Ver.0.01의 전체 패치 내용과 한글패치를 포함합니다. 이전 베타 설치 여부와 관계없이 이 ZIP 하나로 업데이트합니다.')
    guide = update(guide,'게임에서 확인할 곳','전투 결과 수정 (원본 DCM 1.0.4)\n교전 그룹이 비어 전투 종료 보고를 만들 수 없던 경우에도 격침 등 전투 결과가 캠페인 결산으로 전달됩니다. 이전에 누락된 결과는 해당 전투 직전 저장에서 다시 진행해야 반영됩니다. BepInEx의 LogOutput.log에 “READY - DCM90s Beta Ver.0.02 / DCM 1.0.4 battle exit.”가 표시되면 활성 상태입니다.\n\n게임에서 확인할 곳')
    guide = update(guide,'첫 설치 직전 상태로 복원합니다.', '처음 누적 설치기를 사용하기 직전 상태로 복원합니다. 같은 PC로 베타 0.01부터 업데이트했다면 0.01을 적용하기 전까지 되돌아갑니다.')
    # Some v4.7.0 distributions shipped an older intake index for the exact same 051C file.
    # The worker has already verified the source bytes before it records the old/new digest pair.
    world_path = 'tools/steps/03_world/world_ini.py'
    old_guard = "if cols[index]!=pair[0]:raise ValueError('중국 유닛 등록 지문을 확인하세요 · '+key)"
    recognized = """old_index = (key == 'd9_plan_type_051c_ce75ae_e'
                                 and name in ('dcm90_intake/candidates.tsv', 'dcm90_intake/files.tsv')
                                 and prefix == 'dcm90_intake/data/'
                                 and pair[0] == '2a9af57a1ebfb1d2a40231747f5595cdce714f49202f4bd5440891ed3472095b'
                                 and cols[index] == '970a302f687ba759c7cb798bde3916c387546dd60578e2fe7fca75df8b83f256')
                    if cols[index] != pair[0] and not old_index:
                        raise ValueError('중국 유닛 등록 지문을 확인하세요 · '+key)"""
    world = update(read(world_path), old_guard, recognized)
    return {world_path:world.encode(), 'tools/repair.py':repair.encode(), 'tools/start.py':start.encode(),
            'tools/export_mod.py':export.encode(), '사용법.txt':guide.encode(),
            'tools/DCM90s.BattleResultFix.dll':plugin.read_bytes()}


def build(previous, plugin, directory):
    if digest(previous) != SOURCE or digest(plugin) != PLUGIN:
        raise ValueError('Input digest does not match the tested release.')
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        archive = Path(tmp)/OUTPUT
        with ZipFile(previous) as old, ZipFile(archive, 'w', ZIP_DEFLATED, compresslevel=5) as new:
            edits = overrides(old, plugin)
            names = {i.filename.removeprefix(OLD_ROOT) for i in old.infolist()}
            if not (edits.keys() - {'tools/DCM90s.BattleResultFix.dll'}) <= names:
                raise ValueError('Missing upstream files')
            for info in old.infolist():
                if not info.filename.startswith(OLD_ROOT):
                    raise ValueError(info.filename)
                rel = info.filename[len(OLD_ROOT):]
                data = edits.pop(rel) if rel in edits else old.read(info)
                entry = ZipInfo(NEW_ROOT+rel, info.date_time)
                entry.create_system = info.create_system
                entry.external_attr = info.external_attr
                new.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=5)
            for rel,data in edits.items():
                entry = ZipInfo(NEW_ROOT+rel, (2026, 12, 7, 0, 0, 0))
                entry.create_system = 0
                entry.external_attr = 32
                new.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=5)
        with ZipFile(previous) as old, ZipFile(archive) as new:
            changed = overrides(old, plugin)
            expected = {n.removeprefix(OLD_ROOT) for n in old.namelist()} | changed.keys()
            assert len(new.namelist()) == len(expected)
            assert {n.removeprefix(NEW_ROOT) for n in new.namelist()} == expected
            for rel in expected:
                wanted = changed[rel] if rel in changed else old.read(OLD_ROOT+rel)
                assert new.read(NEW_ROOT+rel) == wanted, rel
        archive.replace(directory/OUTPUT)
    print(f'{len(names)} original entries accounted for, {len(expected)} cumulative entries. SHA-256 {digest(directory/OUTPUT)}',flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for arg in ('previous_zip','plugin_dll','output_dir'): p.add_argument(arg,type=Path)
    args=p.parse_args()
    build(args.previous_zip,args.plugin_dll,args.output_dir)
