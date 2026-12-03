"""Build only the mid-16 changes in memory for the existing backed-up patch transaction."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNIT = 'd9_review_1843_rok_kuh1'
AIRFRAME = f'aircraft/{UNIT}.ini'
TABLES = ('dcm90_registry.tsv', 'dcm90_intake/base_registry.tsv', 'dcm90_intake/candidates.tsv')
SUPPORTED = {
    '7d396dd92d8d8517d728c9972ad0b1e9f707290e4221056e8658538285c2fe0c',
    '0012eec73827b618c2868424be3537e0ab704bd50dea79f6fca62a28c33a8e3d',
}
GENERAL = b'[General]'
HIDE = b'HideIn=Encyclopedia,MissionEditor'


def hidden_airframe(data):
    """Recognize both reviewed inputs and the exact output for each."""
    marker = GENERAL + (b'\r\n' if GENERAL + b'\r\n' in data else b'\n')
    addition = marker + HIDE + marker[len(GENERAL):]
    if data.count(addition) == 1:
        if sha256(data.replace(addition, marker, 1)).hexdigest() in SUPPORTED:
            return data
    if sha256(data).hexdigest() not in SUPPORTED or data.count(marker) != 1:
        raise ValueError('수리온 본체가 검수 판본과 달라 원본 재대조가 필요합니다.')
    return data.replace(marker, addition, 1)


def planned_files(mod):
    """Return complete file contents for the caller. No files are written."""
    mod = Path(mod)
    changes = {}
    current = (mod / AIRFRAME).read_bytes()
    updated = hidden_airframe(current)
    if current != updated:
        changes[AIRFRAME] = updated
    for rel in TABLES:
        path = mod / rel
        if rel != TABLES[0] and not path.exists():
            continue
        data = path.read_bytes()
        bom = b'\xef\xbb\xbf' if data.startswith(b'\xef\xbb\xbf') else b''
        lines = data[len(bom):].splitlines(keepends=True)
        kept = []
        for line in lines:
            key, tab, _ = line.partition(b'\t')
            if not tab or key != UNIT.encode('ascii'):
                kept.append(line)
        if kept != lines:
            changes[rel] = bom + b''.join(kept)
    for file in sorted((ROOT / 'overlay').rglob('*.ini')):
        rel = file.relative_to(ROOT / 'overlay').as_posix()
        data = file.read_bytes()
        destination = mod / rel
        if destination.with_suffix('.json').exists():
            raise ValueError(f'같은 이름의 JSON과 충돌합니다: {rel}')
        if destination.exists():
            if data != destination.read_bytes():
                raise ValueError(f'기존 언어표의 다른 판본을 보존합니다: {rel}')
        else:
            changes[rel] = data
    return changes
