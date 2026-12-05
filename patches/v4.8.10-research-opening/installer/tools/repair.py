import hashlib
import json
from pathlib import Path
from registry import registry_bytes
from pair_assets import assemble as assemble_pair

HERE = Path(__file__).resolve().parent
HOST = 'SeaPower.UnitUnlock.dll'
REGISTRY = 'dcm90_registry.tsv'

def sha(value):
    if isinstance(value, Path):
        with value.open('rb') as src:
            return hashlib.file_digest(src, 'sha256').hexdigest()
    return hashlib.sha256(value).hexdigest()

def assemble(mod):
    current = sha(mod / HOST)
    builds = json.loads((HERE / 'hosts.json').read_bytes())
    target = builds.get(current, current)
    if target not in builds.values():
        raise ValueError('설치된 캠페인 DLL이 4.8.9 소련 함선 3종판과 일치하지 않습니다. 확인한 SHA-256: '+current)
    reg = (mod / REGISTRY).read_bytes()
    rows = {s.split('\t')[0]:s.split('\t') for s in reg.decode('utf-8-sig').splitlines()}
    for key in ('wp_rkr_brezhnev','wp_bpk_azov','wp_rkr_lider'):
        row = rows.get(key, [])
        if len(row)!=10:
            raise ValueError('4.8.9 소련 함선 등록이 필요합니다 · '+key)
        for suffix, expected_hash in zip(('.ini','_variants.ini'),row[8:10]):
            path = mod/'vessels'/(key+suffix)
            if not path.is_file() or sha(path)!=expected_hash:
                raise ValueError('기존 함선 파일과 등록표의 지문이 다릅니다 · '+key+suffix)
    changes, _, expected = assemble_pair(mod)
    extra = [line.split('\t') for line in (HERE/'pair_registry.tsv').read_text('utf8').splitlines()]
    updated = registry_bytes(reg, extra)
    if updated!=reg:
        changes[REGISTRY],expected[REGISTRY]=updated,sha(reg)
    if current!=target:
        source=HERE/'hosts'/(target+'.dll')
        if sha(source)!=target:
            raise ValueError('압축을 다시 풀어 주세요. 캠페인 DLL 지문 불일치.')
        changes[HOST],expected[HOST]=source,current
    return changes,['4.8.10 · 함선 5종 연구 계보와 캠페인 오프닝 자판 입력'],expected
