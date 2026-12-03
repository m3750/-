"""Build the manifest from local QA checkpoints. Run from the project workspace root."""
from pathlib import Path
import csv,io,zipfile,hashlib,json,sys,collections
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'tools'))
from locale_ini import layout,decode
OUT=Path('/mnt/data')
def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def write_json(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
master=rows(Path('rounds/prehome/01_units_1708.csv').read_bytes())[:800]
units={r['설치ID']:r for r in master}
languages,files,blobs,roster,provenance={}, {}, {}, {}, {}
def lang(p,sec,key,old,new):
    if not new or new==old: return
    entry=languages.setdefault(p,{}).setdefault((sec.casefold(),key.casefold()),[sec,key,[],new])
    if entry[3]!=new:
        entry[2].append(entry[3])
        entry[3]=new
    if old not in entry[2]:entry[2].append(old)
def file(p,old,data):
    h=sha(data)
    entry=files.setdefault(p,{'from':[],'to':h})
    if entry['to']!=h:
        assert old==entry['to'],p
        entry['from'].append(entry['to']);entry['to']=h
    if old and old!=h and old not in entry['from']:entry['from'].append(old)
    blobs[h]=data
def reg(u,index,old,new,path):
    k=(u,index)
    if k in roster:
        assert roster[k][3]==new or roster[k][3]==old
        if old not in roster[k][2]:roster[k][2].append(old)
        roster[k][3]=new
    else:roster[k]=[u,index,[old],new,path]
for r in rows((OUT/'DCM90s_Group01_Evidence.csv').read_bytes()):
    if r['한국어초안']:
        u=r['설치ID']
        part='aircraft' if units[u]['종류']=='air' else 'vessel'
        lang('language_ko/'+part+'_names.ini',u,r['키'],r['원문값'],r['한국어초안'])
for g in [*range(2,10),*range(11,17)]:
    cp=OUT/f'DCM90s_Group{g:02}_Checkpoint.zip'
    provenance[str(g)]=sha(cp.read_bytes())
    with zipfile.ZipFile(cp) as z:
        if g<10:
            report=next(n for n in z.namelist() if '수정전후' in n or n.endswith('Changes.csv'))
            for r in rows(z.read(report)):
                p=r['파일']
                if not p.startswith('language_'):continue
                sec=r['설치ID'];key=r.get('키',r.get('항목'))
                if p.endswith('/unit_class_names.ini'):
                    sec='DisplayClassNames';key=key.split('.',1)[-1]
                elif p.endswith('/systemgroups.ini'):sec='SystemNames'
                elif p.endswith('/ammunition_names.ini'):sec='AmmunitionNames'
                lang(p,sec,key,r['수정전'],r['수정후'])
            rn='registry_extract/dcm90_registry.tsv'
            def records(side):
                return {r[0]:r for r in csv.reader(io.StringIO(z.read(side+'/'+rn).decode('utf-8-sig')),delimiter='\t') if len(r)==10}
            before,after=records('before'),records('after')
            assert before.keys()==after.keys()
            for u,rec in after.items():
                for i,(a,b) in enumerate(zip(before[u],rec)):
                    if a!=b:
                        target=units[u][{8:'본체 상대경로',9:'변형·편대 상대경로'}[i]] if i in (8,9) else None
                        reg(u,i,a,b,target)
            for n in z.namelist():
                if n.startswith('recovery/'):
                    file(n[9:],None,z.read(n))
                if n.startswith(('after/aircraft/','after/vessels/')):
                    p=n[6:];b='before/'+p
                    file(p,sha(z.read(b)) if b in z.NameToInfo else None,z.read(n))
        else:
            delta=json.loads(z.read('results/review/language_delta.json'))
            source=rows(z.read('results/translation_changes.csv'))
            for r in source:
                t,sec,key,new=r['언어표'],r['섹션'],r['키'],r['수정 후']
                assert delta[t][sec][key]==new
                lang('language_ko/'+t+'.ini',sec,key,r['수정 전'],new)
            assert sum(len(k) for t in delta.values() for k in t.values())==len(source)
            old={}
            if 'results/file_changes.csv' in z.NameToInfo:
                for r in rows(z.read('results/file_changes.csv')):
                    p=r['작업 파일'];old[p]=r['원본 SHA256']
                    assert sha(z.read('results/review/'+p))==r['작업 SHA256']
            for n in z.namelist():
                if n.startswith('results/review/') and n.endswith('.ini'):
                    p=n[len('results/review/'):];file(p,old.get(p),z.read(n))
                    unit=Path(p).stem
                    if unit in units and p==units[unit]['본체 상대경로']:
                        reg(unit,8,old[p],sha(z.read(n)),p)
# Include actual baseline values for patch keys only, to support mixed repair installs.
with zipfile.ZipFile('now/v44/Base.zip') as base:
    for p,edits in languages.items():
        n='components/base/DCM_UnitUnlock_Kotlin/'+p
        if n not in base.NameToInfo:continue
        slots=layout(decode(base.read(n))[0])[1]
        for k,entry in edits.items():
            for _,_,_,v in slots.get(k,[]):
                if v not in entry[2]:entry[2].append(v)
pc=json.loads(Path('rounds/mid16/pc_targets.json').read_bytes())
wanted={(s,p) for r in pc for s,p in r['sources']}
sizes={}
for fn in Path('rounds/installed/inputs').rglob('*구독*.zip'):
    with zipfile.ZipFile(fn) as z, z.open('전체파일목록.csv') as stream:
        for r in csv.DictReader(io.TextIOWrapper(stream,encoding='utf-8-sig',newline='')):
            k=(r['Workshop ID'],r['상대 경로'].replace('\\','/'))
            if k in wanted:
                sizes[k]=int(r['크기'])
for r in pc:
    r['sources']=[[s,p,sizes[(s,p)]] for s,p in r['sources']]
for p,v in json.loads(Path('playtest/tools/group10_checks.json').read_bytes()).items():
    pc.append(dict(path=p,versions=v,sources=[],group=10))
provenance['1']=sha((OUT/'DCM90s_Group01_Evidence.csv').read_bytes())
manifest=dict(language={p:list(edits.values()) for p,edits in languages.items()},files=files,
              registry=list(roster.values()),pc=pc,sources=provenance,
              units=[[r['설치ID'],r['본체 상대경로'],r['변형·편대 상대경로']] for r in master])
with zipfile.ZipFile(HERE/'tools'/'payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    def put(path, data):
        entry=zipfile.ZipInfo(path,(2026,12,3,0,0,0))
        entry.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(entry,data)
    put('manifest.json',write_json(manifest))
    for h in sorted({r['to'] for r in files.values()}):put('sha256/'+h,blobs[h])
print('language',sum(map(len,languages.values())),'files',len(files),'registry',len(roster),'targets',len(pc),'size', (HERE/'tools'/'payload.zip').stat().st_size)
