"""Build only the selected workshop content into an existing DCM90s patch kit."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image

HERE = Path(__file__).resolve().parent
HEADER = re.compile(r'^\[([^\]\r\n]+)\][^\n]*', re.M)
PAIR = re.compile(r'^(?P<key>[\w.-]+)(?P<assign>[ \t]*=[ \t]*)(?P<value>[^\r\n]*)', re.M)
AMMO_LABELS = {
    'wp_sa-n-11': ('9M311K', '코르티크', '함대공미사일'),
    'wp_sa-n-20': ('48N6', 'S-300FM', '함대공미사일'),
    'wp_sa-n-20b': ('48N6D', 'S-300FM-1', '함대공미사일'),
    'wp_sa-n-28a': ('9M96', '레두트', '함대공미사일'),
    'wp_ss-n-26a': ('P-800', '오닉스', '대함미사일'),
    'wp_ss-n-27a': ('3M54K', '칼리브르', '대함미사일'),
    'wp_ss-n-27b': ('SS-N-27B', '칼리브르', '미사일'),
    'wp_ugst-1': ('UGST', '피지크', '어뢰'),
    'wp_rgb-60': ('RGB-60', 'RGB-60', '대잠 로켓'),
    'wp_kashtan_9m311': ('9M311', '코르티크', '함대공미사일'),
    'wp_upk-6': ('UPK-6', 'UPK-6', '어뢰'),
}
KIND_KO = {'sensors': '센서', 'weapons': '무장', 'combatsystems': '전투체계'}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sections(text):
    heads = list(HEADER.finditer(text))
    for i, head in enumerate(heads):
        yield head[1], text[head.end():heads[i+1].start() if i+1 < len(heads) else len(text)]


def read_source(archive, wid):
    prefix = '원본/Steam-1/' + wid + '/'
    files = {k[len(prefix):]:archive.read(k) for k in archive.namelist() if k.startswith(prefix) and not k.endswith('/')}
    inventory = csv.DictReader(io.StringIO(archive.read('원본파일.csv').decode('utf-8-sig')))
    expected = {r['파일']:r['SHA256'] for r in inventory if r['창작마당 ID'] == wid and r['라이브러리'] == 'Steam-1'}
    if not files or {k:digest(b) for k,b in files.items()} != expected:
        raise ValueError('수집본 해시 불일치 '+wid)
    return files


def build_ship(files, spec, payload, tables):
    uid, prefix = spec['unit'], spec['prefix']
    art = {}
    for name in files:
        p = PurePosixPath(name)
        if name.startswith('assets/models/'):
            art[name] = 'assets/'+prefix+'models/'+name.removeprefix('assets/models/')
        elif p.parts[0] in ('ships','assets','weapons'):
            art[name] = str(p.with_name(prefix+p.name))
    # Stock mesh folders must stay addressable. Only the donor's loose files get private names.
    paths = {old.casefold():new for old,new in art.items()}
    short_art = {PurePosixPath(k).name.casefold():v for k,v in art.items() if not k.startswith('assets/models/')}
    sys_names, ammo_names, extensions = {}, {}, {}
    for name in files:
        if name.startswith('ammunition/') and name.endswith('.ini'):
            stem = PurePosixPath(name).stem
            ammo_names[stem.casefold()] = prefix+stem
        if not name.startswith('systems/') or not name.endswith('.ini'):
            continue
        kind = PurePosixPath(name).stem
        selected = []
        for sec, body in sections(files[name].decode('utf-8-sig')):
            if sec == 'General' or not PAIR.search(body):
                continue
            if not re.fullmatch(r'[A-Za-z0-9_-]+',sec):
                raise ValueError('Unexpected system heading '+sec)
            sys_names[sec.casefold()] = prefix+sec
            if uid == 'wp_rkr_lider' and kind == 'combatsystems':
                body, count = re.subn(r'(?m)^CICSlots=128(?=\r?$)', 'CICSlots=96',body)
                if count != 1:
                    raise ValueError('Lider combat-system baseline changed')
            selected.append('['+prefix+sec+']'+body)
            for lang in ('ko','en'):
                tables['language_'+lang+'/systemgroups.ini'].append(
                    ['SystemNames',prefix+sec,[],sec.replace('_',' ')+'|'+KIND_KO[kind]+' · '+spec['short']])
        if selected:
            extensions['systems/'+prefix+kind+'.ini'] = '#!extend '+name+'\n'+'\n'.join(selected)

    def rewrite(text):
        def replace(match):
            key, assign, raw = match.groups()
            v = re.split(r'[ \t]*(?://|;|#)',raw,maxsplit=1)[0].strip()
            if not v: return match[0]
            folded = v.casefold()
            new = v
            if key == 'SystemName':
                new = sys_names.get(folded,v)
                if uid == 'wp_bpk_azov' and folded == 's-300f':
                    new = 'SA-N-6'  # existing game ID used by the imported Kirov variant
            elif re.fullmatch(r'Ammunition\d*', key):
                new = ammo_names.get(folded,v)
            elif folded in paths:
                new = paths[folded]
            elif folded.startswith('assets/models/'):
                new = 'assets/'+prefix+'models/'+v[len('assets/models/'):]
            elif key in ('Material','ResourcesMaterial','FlagTexture','HullnumberTexture','EmblemTexture','LiveryTexture'):
                suffix = '.ini' if key in ('Material','ResourcesMaterial') else '.png'
                leaf = folded if folded.endswith(suffix) else folded+suffix
                if leaf in short_art:
                    new = PurePosixPath(short_art[leaf]).name
                    if not folded.endswith(suffix):new = new[:-len(suffix)]
            return key+assign+raw.replace(v,new,1)
        return PAIR.sub(replace,text)

    for name, text in extensions.items():
        payload[name] = rewrite(text).encode('utf-8')
    for name,data in files.items():
        p = PurePosixPath(name)
        if name in art: out = art[name]
        elif p.parts[0] == 'ammunition': out = 'ammunition/'+ammo_names[p.stem.casefold()]+'.ini'
        elif p.parts[0] == 'vessels' or p.parts[0] == 'animations': out = name
        elif name == 'ui/profiles/'+uid+'.png': out = name
        else: continue
        if out in payload: raise ValueError('File collision '+out)
        if p.suffix.lower() == '.ini':
            text = rewrite(data.decode('utf-8-sig'))
            if name.endswith('_variants.ini'):
                if uid == 'wp_rkr_lider':
                    text, count = re.subn(r'(?m)^(Nation=Soviet)(\r?)$', r'\1\2\nServiceDate=2035|2049\2',text)
                    if count != 4: raise ValueError('Lider variant layout changed')
                if uid == 'wp_rkr_brezhnev':
                    text, count = re.subn(r'(?m)^NumberOfVariants=2(?=\r?$)','NumberOfVariants=1',text)
                    if count != 1: raise ValueError('1293 variant layout changed')
            data = text.encode('utf-8')
        payload[out] = data
    if uid == 'wp_bpk_azov':
        with Image.open(io.BytesIO(files['1.jpg'])) as pic:
            picture = io.BytesIO()
            pic.convert('RGB').save(picture,format='PNG')
            payload['ui/profiles/'+uid+'.png'] = picture.getvalue()
    old_names = dict((m['key'],m['value'].strip()) for m in PAIR.finditer(files['language_en/vessel_names.ini'].decode('utf-8-sig')))
    names = {'Type':spec['type'], 'Default':spec['name']+','+spec['short'], 'DefaultDescription':spec['description']}
    names.update({'Variant'+str(i):v for i,v in enumerate(spec['variants'],1)})
    for lang in ('ko','en'):
        base = 'language_'+lang+'/'
        for k,v in names.items():
            tables[base+'vessel_names.ini'].append([uid,k,[old_names.get(k,'')],v])
        tables[base+'unit_class_names.ini'].append(['DisplayClassNames',uid,[],spec['name']])
        for old,new in ammo_names.items():
            label = AMMO_LABELS[old]
            tables[base+'ammunition_names.ini'].append(['AmmunitionNames',new,[],','.join((*label,spec['short']+' 탑재용 '+label[2]+'.'))])
    ship = 'vessels/'+uid
    return [uid,'Soviet','ship',str(spec['year']),str(spec['last']),str(spec['cap']),str(spec['derivative']),spec['stage'],
            digest(payload[ship+'.ini']),digest(payload[ship+'_variants.ini'])]


def build(source, output):
    specs = json.loads((HERE/'roster.json').read_text('utf-8'))
    payload, tables, registry, wide = {},defaultdict(list),[],[]
    with ZipFile(source) as archive:
        for wid,spec in specs.items():
            registry.append(build_ship(read_source(archive,wid),spec,payload,tables))
            wide.append([spec['unit'],'',spec['name'],'0','Soviet','ship',str(spec['year']),spec['stage'],spec['description']])
    output.mkdir(exist_ok=True,parents=True)
    with ZipFile(output/'payload.zip','w',ZIP_DEFLATED,compresslevel=5) as z:
        for path, data in sorted(payload.items()):
            z.writestr(path,data)
    manifest = dict(assets={p:digest(b) for p,b in payload.items()},tables=tables,registry=registry)
    (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1),encoding='utf-8')
    (output/'wide.tsv').write_bytes(('\n'.join('\t'.join(row) for row in wide)+'\n').encode())
    print('Payload files',len(payload),'localized fields',sum(map(len,tables.values())))


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('collector_zip',type=Path)
    cli.add_argument('tools_dir',type=Path)
    args = cli.parse_args()
    build(args.collector_zip,args.tools_dir)
