"""Build private ammunition variants and bind only the verified Chinese unit definitions."""
import hashlib
import json
import re
from pathlib import Path

from locale_ini import decode, layout, patch
from locations import steam

ROOT = Path(__file__).resolve().parent
INTAKE = 'dcm90_intake/data/'
DATABASES = ('dcm90_registry.tsv', 'dcm90_intake/base_registry.tsv',
             'dcm90_intake/candidates.tsv', 'dcm90_intake/files.tsv', 'dcm90_package.tsv')

def sha(value):
    if isinstance(value, Path):
        with value.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    return hashlib.sha256(value).hexdigest()

def rebound(data, mapping):
    """Token-level edits preserve pylon anchors, date selectors, comments and encoding."""
    text, bom, codec = decode(data)
    lines, slots, _ = layout(text)
    used = set()
    for (sec, key), found in slots.items():
        dates = key.startswith('datebased_')
        is_station = re.fullmatch(r'station\d+', key) and ('weapon' in sec or 'loadout' in sec)
        if not (dates or is_station or re.fullmatch(r'ammunition\d*', key)):
            continue
        pattern = r'(?<=,)(\s*)([\w.-]+)(?=\s*(?:\||$))' if dates else r'(?:^|(?<=,))(\s*)([\w.-]+)(?=\s*(?:\||,|$))'
        def replace(match):
            key = match[2].lower()
            if key in mapping:
                used.add(key)
                return match[1] + mapping[key]
            return match[0]
        for idx, start, end, value in found:
            revised = re.sub(pattern, replace, value)
            lines[idx] = lines[idx][:start] + revised + lines[idx][end:]
    if used != set(mapping):
        raise ValueError('탑재 위치 불일치 · ' + ', '.join(sorted(set(mapping) - used)))
    return bom + ''.join(lines).encode(codec)

def libraries(mod):
    roots = [s/'steamapps/workshop/content/1286220' for s in steam()]
    roots.extend(p/'workshop/content/1286220' for p in mod.parents if p.name.lower() == 'steamapps')
    return list(dict.fromkeys(roots))

def make_round(data, spec):
    if sha(data) != spec['before']:
        raise ValueError('탄종 원본 지문 불일치')
    edits = [(s, k, {old}, new) for s, k, old, new in spec['edits']]
    result, problems, count = patch(data, edits)
    if problems or count != len(edits) or sha(result) != spec['after']:
        raise ValueError('탄종 필드 또는 결과 지문 불일치 · '+spec['name'])
    return result

def assemble(mod):
    spec = json.loads((ROOT/'rules.json').read_bytes())
    if sha(mod/'SeaPower.UnitUnlock.dll') not in spec['builds']:
        raise ValueError('v4.8.0 설치본이 필요합니다. 이전 패치의 01_Run.cmd를 먼저 실행하세요.')
    roots = libraries(mod)
    changes, expected, notes = {}, {}, []
    transfers, dependencies, names = {}, {}, set()
    ready = {}
    def put(rel, data):
        old = mod/rel
        if rel in changes and changes[rel] != data:
            raise ValueError('서로 다른 패치가 같은 경로를 사용합니다 · '+rel)
        before = sha(old) if old.is_file() else None
        if before != sha(data):
            changes[rel] = data
            expected[rel] = before
    def resolve(key):
        if key in ready:
            return ready[key]
        r = spec['rounds'][key]
        dest = 'ammunition/'+key+'.ini'
        if (mod/dest).is_file():
            if sha(mod/dest) != r['after']:
                raise ValueError('별도 수정된 패치 탄종을 보존했습니다 · '+dest)
            ready[key] = (mod/dest).read_bytes()
            return ready[key]
        original = 'ammunition/'+r['original']+'.ini'
        # Prefer local overrides. Do not silently bypass an edited active original.
        for prefix in ('', INTAKE):
            p = mod/(prefix+original)
            if p.is_file():
                if sha(p) == r['before']:
                    ready[key] = make_round(p.read_bytes(), r)
                else:
                    ready[key] = None
                return ready[key]
        sources = [base/sid for base in roots for sid in r['providers']]
        sources.extend(p for p in mod.parent.iterdir() if p.is_dir() and p != mod)
        for folder in sources:
            p = folder/original
            if p.is_file() and sha(p) == r['before']:
                ready[key] = make_round(p.read_bytes(), r)
                return ready[key]
        ready[key] = None
        return None
    active = 0
    for uid, u in spec['units'].items():
        rel = u['path']
        for prefix in ('', INTAKE):
            path = mod/(prefix+rel)
            if not path.is_file():
                continue
            original = path.read_bytes()
            h = sha(original)
            if h not in (u['before'],u['after']):
                notes.append('사용자 또는 다른 버전의 유닛 유지 · '+prefix+rel)
                continue
            needed = set(u['map'].values())
            missing = sorted(k for k in needed if resolve(k) is None)
            if missing:
                if h == u['after']:
                    raise ValueError('적용된 유닛의 탄종 복구에 필요한 원본 누락 · '+uid)
                notes.append('원본 확인 후 적용 가능 · '+uid+' · '+', '.join(spec['rounds'][k]['name'] for k in missing))
                continue
            if h != u['after']:
                result = rebound(original, u['map'])
                if sha(result) != u['after']:
                    raise ValueError('유닛 패치 결과 지문 불일치 · '+uid)
                put(prefix+rel, result)
            for key in needed:
                rr = 'ammunition/'+key+'.ini'
                for pre in set(('',prefix)):
                    current = mod/(pre+rr)
                    if current.is_file() and sha(current) != sha(ready[key]):
                        raise ValueError('수정된 패치 탄종 보존 · '+pre+rr)
                    put(pre+rr, ready[key])
                names.add(key)
            transfers[prefix+rel] = (u['before'],u['after'])
            dependencies.setdefault(uid,set()).update(needed)
            active += int(not prefix)
    for db in DATABASES:
        file = mod/db
        if not file.is_file():
            continue
        raw = file.read_bytes()
        txt,bom,codec = decode(raw)
        result = []
        listed = set()
        for line in txt.splitlines(keepends=True):
            body = line.rstrip('\r\n')
            cells = body.split('\t')
            uid = cells[0]
            field = None
            if db == 'dcm90_package.tsv' and len(cells)==2:
                target, field = cells[0],1
            elif uid in dependencies and len(cells) in (3,10):
                target = cells[1] if len(cells)==3 else spec['units'][uid]['path']
                field = 2 if len(cells)==3 else 8
                if db.startswith('dcm90_intake/') and (mod/(INTAKE+target)).is_file():
                    target = INTAKE+target
                if len(cells)==3:
                    listed.add((uid,cells[1]))
            if field is not None and target in transfers:
                before,after = transfers[target]
                if cells[field] in (before,after):
                    cells[field] = after
                elif db != 'dcm90_package.tsv':
                    raise ValueError('등록 지문 불일치 · '+db+' · '+uid)
            result.append('\t'.join(cells)+line[len(body):])
        if db == 'dcm90_intake/files.tsv':
            newline = '\r\n' if '\r\n' in txt else '\n'
            for uid,needed in sorted(dependencies.items()):
                if INTAKE+spec['units'][uid]['path'] not in transfers:
                    continue
                for key in sorted(needed):
                    rel = 'ammunition/'+key+'.ini'
                    if (uid,rel) not in listed:
                        if result and not result[-1].endswith(('\n','\r')):
                            result.append(newline)
                        result.append(uid+'\t'+rel+'\t'+spec['rounds'][key]['after']+newline)
        put(db,bom+''.join(result).encode(codec))
    for lang in ('ko','en'):
        rel = 'language_'+lang+'/ammunition_names.ini'
        raw = (mod/rel).read_bytes() if (mod/rel).is_file() else b''
        slots = layout(decode(raw)[0])[1]
        edits = []
        for key in sorted(names):
            cfg = spec['rounds'][key]
            options = slots.get(('ammunitionnames',cfg['original']),[])
            label = options[0][-1] if options and options[0][-1] else cfg[lang]
            edits.append(('AmmunitionNames', key, {label}, label))
        if edits:
            result, conflicts, _ = patch(raw, edits)
            if conflicts:raise ValueError('기존 탄종 표시 이름이 다릅니다 · '+rel)
            put(rel,result)
    return changes, [f'확인된 활성 유닛 {active}개 · 사용 탄종 정의 {len(names)}개',*notes],expected
