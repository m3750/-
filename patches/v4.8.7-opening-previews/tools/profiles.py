"""Locate complete profiles by unit ID, author-provided aliases and reviewed families."""
import csv
import gzip
import json
import re
import tempfile
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path
from PIL import Image
from locations import steam
from delta import sha

HERE = Path(__file__).resolve().parent
DIR = Path('ui/profiles')
ID = re.compile(r'[a-z0-9][a-z0-9_.+\-]*', re.I)
REVIEW = re.compile(r'^d9_(?:review|dcm_if)_(\d+)_(.+)$')
HASH_ALIAS = re.compile(r'^d9_(.+)_[a-f0-9]{6}(?:_e)?$')
TRIM = re.compile(r'_(?:early|late|mlu|updated|preset|[12]\d{3}|uk|turkey|australia|greece|egypt|qatar|croatia|argentina|indonesia)$')
# Only match a known designation; punctuation and national prefixes vary by supplier.
RULES = [
    (r'f123|brandenburg', 'ger_ffg_f123_2015_essm ger_ffg_f123_2007 ger_ffg_f123_1994'),
    (r'charles.?de.?gaulle', 'fr_cvn_charles-de-gaulle'),
    (r'(^|_)ao_leaf|bayleaf|appleleaf', '@leaf'),
    (r'(^|_)rc[-_]?135', '@rc135'),
    (r'(?:^|_)(?:p[-_]?8a?|p8)(?:_|$)', 'boeing_p-8a'),
    (r'wedgetail|(?:^|_)e[-_]?7[at](?:_|$)', 'raaf_e-7a'),
    (r'ita_(?:e)?av[-_]?8b', '@it_av8 spa_av-8b_plus'),
    (r'(?:e)?av[-_]?8b', 'spa_av-8b_plus usmc_av_8b'),
    (r'(?:rnaf|nor)_f[-_]?16a', '@no_f16 usaf_f-16a_block15'),
    (r'(?:^|_)f[-_]?16am?(?:[-_0-9]|$)', 'usaf_f-16a_block15 rnzaf_f-16a'),
    (r'(?:^|_)f[-_]?16c', 'usaf_f-16c25 haf_f-16c-bl50'),
    (r'rafale[_-]c(?:_|$)', 'exp_rafale_c fr_rafale_c'),
    (r'rafale[_-]b(?:_|$)', 'exp_rafale_b fr_rafale_b'),
    (r'rafale[_-]m(?:_|$)', 'fr_rafale_m'),
    (r'(?:^|_)usn_p[-_]?3c', '@us_p3c ger_p-3c'),
    (r'(?:^|_)a?p[-_]?3c', 'ger_p-3c raaf_p-3c'),
    (r'sh[-_]?2f', '@sh2f usn_sh-2f'),
    (r'wessex|^(?:ran_)?h34(?:_australia|_sar)?$', 'rn_wessex_has1 rn_wessex_has3 ran_wessex_has31a @wessex'),
    (r'aw[-_]?159|wildcat_hma', '@aw159'),
    (r'mh[-_]?60r', 'usn_mh-60r dk_mh-60r'),
    (r'sa[-_.]?(?:316|319)|alouette[_-](?:iii|3)(?:_|$)', 'fr_sa-319'),
    (r'aliaca', '@aliaca'),
    (r'camcopter|schiebel_s[-_]?100', '@s100 fr_camcopters'),
    (r'mig[-_]?29a', 'wp_mig-29a'),
    (r'(?:^|_)e[-_]?2d(?:_|$)', 'usn_e-2d'),
    (r'(?:^|_)mq[-_]?9a?(?:_|$)', 'usaf_mq-9a'),
    (r'f124|ffg_sachsen', 'ger_ffg_f124 ger_ffg_f124_mlu'),
]
RULES = [(re.compile(expr), providers.split()) for expr,providers in RULES]

def image_state(path):
    if not path.is_file():
        return '없음'
    if path.stat().st_size > 48_000_000:
        return '대형 파일 보존'
    try:
        with Image.open(path) as im:
            if im.format != 'PNG':
                return '손상'
            if im.width * im.height > 16_777_216:
                return '대형 파일 보존'
            im.verify()
        with Image.open(path) as im:
            rgba=im.convert('RGBA')
            bbox=rgba.getchannel('A').point(lambda v: 255 if v>=16 else 0).getbbox()
            if bbox is None:
                return '빈 그림'
            sample=rgba.crop(bbox)
            sample.thumbnail((192,96),Image.Resampling.NEAREST)
            pixels=[(r,g,b,a) for r,g,b,a in sample.getdata() if a>=16]
            if not pixels or len({p[:3] for p in pixels})<2:
                return '빈 그림'
            # Generated OBJ previews fit one edge of 640x220. Thin or tall parts
            # (aircraft nose, ship keel, helicopter cabin) often have width <640.
            if (im.width==640 and im.height<=220) or (im.width<=640 and im.height==220):
                opaque=[(r,g,b) for r,g,b,a in pixels if a>=245]
                mesh=sum(abs(g-r-8)<=2 and abs(b-g-9)<=2 for r,g,b in opaque)
                if opaque and mesh/len(opaque)>.92:
                    return '단일 메시'
            bw,bh=bbox[2]-bbox[0],bbox[3]-bbox[1]
            if bw < im.width*.52 and bh < im.height*.52 and min(bw,bh)>=3:
                return '투명 여백 과다'
            return '정상'
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return '손상'

def logical(key, catalog):
    record=catalog.get(key)
    if record and record[0]!=key:
        return record[0]
    match=REVIEW.match(key) or HASH_ALIAS.match(key)
    return match.groups()[-1] if match else key

def family(raw):
    for expression,keys in RULES:
        if expression.search(raw):
            return keys
    return []

def profile_dirs(mod):
    roots=[p for p in mod.parents if p.name.casefold()=='steamapps']
    roots += [p/'steamapps' for p in steam()]
    mods=[mod,mod.parent/'original']
    mods += sorted(mod.parent.iterdir())
    for root in dict.fromkeys(roots):
        workshop=root/'workshop/content/1286220'
        if workshop.is_dir():
            mods.extend(sorted(workshop.iterdir()))
    return [p/DIR for p in dict.fromkeys(mods) if (p/DIR).is_dir()]

def model_signature(path):
    """Match the same visual assembly (mesh groups/materials), not just a filename."""
    data=path.read_bytes()
    if len(data)>3_000_000:return None
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):
        text=data.decode('utf-16',errors='replace')
    else:
        text=data.decode('utf-8-sig',errors='replace')
    section=''
    parts=[]
    root=None
    for line in text.splitlines():
        line=line.partition('#')[0].partition(';')[0].strip().lower()
        if line.startswith('['):
            section=line.strip('[] ')
            continue
        k,sep,val=line.partition('=')
        if not sep:continue
        k,val=k.strip(),val.strip().replace(chr(92),'/')
        if not val:continue
        if section=='models' and k=='resourcesroot':
            root=val
        if k in ('resourcesroot','resourcesfolder','resourcesmesh','mesh','resourcesmaterial','resourcesmeshfolder','resourcesmaterialfolder'):
            parts.append((section,k,val))
    if not root or '/' not in root or len(parts)<3:return None
    return (path.parent.name,tuple(parts))


_scratch = None

def trim_margin(path):
    global _scratch
    if _scratch is None:
        _scratch = tempfile.TemporaryDirectory(prefix='dcm90s-profile-')
    dest=Path(_scratch.name)/(sha(path)+'.png')
    if not dest.is_file():
        with Image.open(path) as im:
            rgba=im.convert('RGBA')
            bbox=rgba.getchannel('A').point(lambda a: 255 if a>=8 else 0).getbbox()
            crop=rgba.crop(bbox)
            border=max(2,round(max(crop.size)*.03))
            framed=Image.new('RGBA',(crop.width+2*border,crop.height+2*border))
            framed.paste(crop,(border,border))
            framed.save(dest)
    return dest

def plan(mod,put):
    cat=json.loads(gzip.decompress((HERE/'assets.json.gz').read_bytes()))
    photos=json.loads((HERE/'photos.json').read_bytes())
    legacy=json.loads((HERE/'legacy.json').read_bytes())
    with (mod/'dcm90_registry.tsv').open(encoding='utf-8-sig') as f:
        targets={r[0].lower() for r in csv.reader(f,delimiter='\t') if len(r)==10}
    definitions={}
    for base in (mod,mod.parent/'original'):
        for kind in ('vessels','aircraft'):
            folder=base/kind
            for path in folder.glob('*.ini'):
                k=path.stem.lower()
                if not re.search(r'_(?:variants?|loadouts?|magazines?|names|squadrons?)$',k):
                    targets.add(k)
                    definitions.setdefault(k,path)
    targets.update(p.stem.lower() for p in (mod/DIR).glob('*.png'))
    # The stock yard can list these by raw ID even when a campaign override uses
    # an alias. Cover both thumbnail and detail lookups in the active local mod.
    targets.update(logical(k,cat) for k in list(targets))
    targets.add('rn_ao_leaf')
    targets=sorted(k for k in targets if ID.fullmatch(k))
    known_units=set(targets).union(cat)
    index=defaultdict(list)
    byraw=defaultdict(list)
    byreview=defaultdict(list)
    byfolder={}
    for folder in profile_dirs(mod):
        byfolder.setdefault(folder.parent.parent.name,[]).append(folder)
        for p in sorted(folder.iterdir()):
            if p.suffix.lower()=='.png':
                index[p.stem.casefold()].append(p)
    for k in sorted(set(cat).union(targets)):
        byraw[logical(k,cat)].append(k)
        match=REVIEW.match(k)
        if match:
            byreview[match[1]].append((logical(k,cat),k))

    status=lru_cache(maxsize=None)(image_state)
    @lru_cache(maxsize=None)
    def art(digest):
        src=HERE/'art'/digest
        if not src.is_file() or sha(src)!=digest or status(src) not in ('정상','투명 여백 과다'):
            raise ValueError('동봉 이미지 검증 실패 · '+digest)
        return trim_margin(src) if status(src)=='투명 여백 과다' else src
    @lru_cache(maxsize=None)
    def choose(k):
        if k.startswith('@'):
            return art(photos[k[1:]]['hash']), '공개 전용 자료'
        rec=cat.get(k)
        paths=index.get(k,())
        for p in paths:
            if status(p)=='투명 여백 과다':
                return trim_margin(p), '원본 그림 여백 정리'
            if status(p)=='정상':
                return p, '설치본'
        if rec:
            for provider, name in rec[2] + rec[3]:
                rel=Path(name.replace(chr(92),'/'))
                if rel.is_absolute() or '..' in rel.parts or ':' in name:continue
                for folder in byfolder.get(provider,()):
                    supplied=folder.parent.parent/rel
                    if status(supplied)=='투명 여백 과다':return trim_margin(supplied),'창작마당 그림 여백 정리'
                    if status(supplied)=='정상':return supplied, '창작마당'
        if rec and rec[1]:
            return art(rec[1]), '기존 패치'
        return None,None
    def candidates(key,raw):
        yield key,'전용'
        yield raw,'전용'
        for source_id in dict.fromkeys((key,raw)):
            for suffix in ('_0','_1'):
                numbered=source_id+suffix
                if numbered in index or numbered in known_units:
                    yield numbered,'번호가 붙은 전용 이미지'
        for sibling in byraw[raw]:
            yield sibling,'같은 원본'
        # Some campaign entries append a nation / era to the donor ID, e.g.
        # fr_sa-319_greece. Only walk toward a known base, never an arbitrary prefix.
        base=raw
        while True:
            shorter=TRIM.sub('',base)
            if shorter==base: break
            base=shorter
            yield base,'같은 기종·함급'
            for sibling in byraw.get(base,()):
                yield sibling,'같은 기종·함급'
        parts=raw.split('_')
        for end in range(len(parts)-1,1,-1):
            stem='_'.join(parts[:end])
            if stem in cat and logical(stem,cat)==stem and len(parts[end-1])>=3:
                yield stem,'같은 기본형'
        match=REVIEW.match(key)
        if match:
            related=sorted(byreview.get(match[1],()),key=lambda row:len(row[0]))
            for other,k in related:
                if raw.startswith(other+'_'):
                    yield k,'같은 연구 원본'
        for other in legacy.get(key,legacy.get(raw,())):
            yield other,'기존 패치 대응표'
        for other in family(raw):
            yield other,'같은 기종·함급'
            for sibling in byraw.get(other,()):
                yield sibling,'같은 기종·함급'
    models=defaultdict(list)
    keys_by_model={}
    for key,path in definitions.items():
        if ID.fullmatch(key):
            sig=model_signature(path)
            if sig:
                models[sig].append(key)
                keys_by_model[key]=sig
    counts=Counter()
    rows=[]
    pending={}
    available={}
    for key in targets:
        dest=mod/DIR/(key+'.png')
        old=status(dest)
        raw=logical(key,cat)
        if old in ('정상','대형 파일 보존'):
            rows.append((key,raw,old,'유지',str(dest)));counts['유지']+=1;continue
        options=list(candidates(key,raw))
        options.extend((k,'동일 모델·재질') for k in models.get(keys_by_model.get(key),()))
        pending[key]=(raw,old,options)
    while pending:
        progress = False
        for key, (raw, old, options) in list(pending.items()):
            seen = set()
            for candidate, relation in options:
                if candidate in seen:
                    continue
                seen.add(candidate)
                source, origin = choose(candidate)
                if not source and candidate in available:
                    source = available[candidate]
                    origin = '같은 패치의 이미지'
                if source:
                    put(DIR / (key + '.png'), source)
                    rows.append((key, raw, old, relation + ' / ' + origin, candidate + ' | ' + str(source)))
                    counts['연결'] += 1
                    available[key] = source
                    del pending[key]
                    progress = True
                    break
        if not progress:
            break
    for key, (raw, old, _) in pending.items():
        rows.append((key, raw, old, '게임 내 확인 필요', ''))
        counts['추가 확인'] += 1
    return sorted(rows),counts
