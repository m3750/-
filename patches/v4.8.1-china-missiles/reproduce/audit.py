import sys,json,zipfile,re,hashlib,glob
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
INPUT = Path(sys.argv[1])
m = SimpleNamespace(cat=json.loads((INPUT/'catalog.json').read_bytes()), source=zipfile.ZipFile(INPUT/'source.zip'), base=zipfile.ZipFile(INPUT/'Base.zip'))
m.reg = {row[0]:row for row in __import__('csv').reader((INPUT/'test_registry.tsv').open(encoding='utf-8-sig'),delimiter='\t') if len(row)==10}
def unit_bytes(k):
 row=m.reg[k]
 rel=('aircraft/' if row[2]=='air' else 'vessels/')+k+'.ini'
 h=m.cat['files'].get(k,{}).get(rel)
 if h in m.source.NameToInfo:return m.source.read(h)
 for p in ('payload/','components/base/DCM_UnitUnlock_Kotlin/','components/base/DCM_UnitUnlock_Kotlin/dcm90_intake/data/'):
  if p+rel in m.base.NameToInfo:return m.base.read(p+rel)
 return b''
m.ini=unit_bytes
W=json.loads((INPUT/'world_china.json').read_bytes())
Z={}; native=defaultdict(dict); local=defaultdict(dict)
def sha(b):return hashlib.sha256(b).hexdigest()
for fn in sorted((INPUT/'subscriptions').glob('*.zip')):
 z=zipfile.ZipFile(fn)
 for n in z.namelist():
  a=n.lower().split('/')
  if len(a)<5 or a[0]!='configs' or not n.lower().endswith('.ini'):continue
  if a[3] not in ('ammunition','vessels','aircraft','land_units'):continue
  native['/'.join(a[3:])][a[2]]=(z,n)
for k,fs in m.cat['files'].items():
 for rel,h in fs.items():
  if rel.startswith('ammunition/') and h in m.source.NameToInfo:local[rel.lower()][h]=(m.source,h)
prefix='components/base/DCM_UnitUnlock_Kotlin/'
for n in m.base.namelist():
 if n.startswith(prefix+'ammunition/') and n.endswith('.ini'):
  rel=n[len(prefix):].lower();local[rel][sha(m.base.read(n))]=(m.base,n)
def decode(b):
 if b.startswith((b'\xff\xfe',b'\xfe\xff')):return b.decode('utf16')
 return b.decode('utf-8-sig',errors='replace')
@lru_cache(maxsize=8192)
def read(p):return p[0].read(p[1])
def fields(b):
 vals={};sec=''
 for line in decode(b).splitlines():
  line=line.split('//',1)[0].strip()
  if line.startswith('[') and ']' in line:sec=line[1:line.index(']')].lower();continue
  if not line or line[0] in '#;' or '=' not in line:continue
  k,v=line.split('=',1);vals[sec,k.strip().lower()]=v.split(' #',1)[0].split(';',1)[0].strip()
 return vals
def links(f):
 out={}
 for (sec,k),v in f.items():
  if k.startswith('datebased_'):
   out[sec,k]=[x.split(',',1)[1].strip().lower() for x in v.split('|') if re.fullmatch(r'\s*\d+\s*,\s*[a-zA-Z][\w.-]*\s*',x)]
   continue
  if re.fullmatch('ammunition[0-9]*',k) or (re.fullmatch('station[0-9]+',k) and ('weapon' in sec or 'loadout' in sec)):
   p=[s.split('|')[0].strip().lower() for s in re.split('[,;]',v)]
   out[sec,k]=[s for s in p if re.fullmatch(r'[a-z][a-z0-9_.-]*',s) and not s.startswith('datebased_') and s not in ('none','empty','null','false','true')]
 return out
def get_native(rel,provs):
 ns=native.get(rel,{})
 for pv in provs:
  if pv in ns:return ns[pv]
 if ns:
  if len(set(sha(read(p)) for p in ns.values()))==1:return next(iter(ns.values()))
def dataref(k,relname):
 rel=relname.lower()
 h=m.cat['files'].get(k,{}).get(rel)
 if h in m.source.NameToInfo:return (m.source,h)
 if (prefix+rel) in m.base.NameToInfo:return m.base,prefix+rel
 if len(local.get(rel,{}))==1:return next(iter(local[rel].values()))
def candidate(s):
 return bool(re.search(r'(?:aim|aas?|asm|agm|ssm|ss-n|sa-n|sam|missile|exocet|harpoon|(?:^|[_-])(?:pl|hq|hy|yj|c|yu|kd|cm|sd|cy|sy|kh|r|ld|tl)[-_]?\d|(?:^|_)at[-_]?\d|sting|penguin|sparrow|seacat|seaslug|sea.?dart|sea.?wolf|mistral|crotale|gabriel|silkworm|seersucker)',s))
if __name__=='__main__':
 aliases={};ident=defaultdict(set);units={};items={};shared=defaultdict(set)
 for k,row in m.reg.items():
  iscn=k in W
  if not iscn:
   for ss in links(fields(m.ini(k))).values():
    for s in ss:shared[s].add(row[1])
   continue
  raw=W[k]['raw'];folder='aircraft/' if W[k]['kind']=='air' else 'vessels/'; prov=m.cat['sources'].get(k,[]);b=m.ini(k)
  if b.lstrip().startswith(b'#!alias'):
   a=decode(b).splitlines()[0].split()[-1].lower(); raw=Path(a).stem;u=get_native(a,prov)
   if u:b=read(u)
   else:aliases[k]=a
  pool=set();un=set(); resolved=defaultdict(set)
  for suff in ('','_variants','_loadouts'):
   rel=folder+k+suff+'.ini';org=get_native(folder+raw+suff+'.ini',prov); dr=dataref(k,rel)
   dat=b if not suff else read(dr) if dr else read(org) if org else b''
   f=fields(dat); rr=links(fields(read(org))) if org else {}
   for pos,refs in links(f).items():
    for i,s in enumerate(refs):
     sr=rr.get(pos,[]); label=sr[i] if len(sr)==len(refs) and s.startswith('d17a_') else s
     path='ammunition/'+s+'.ini'; p=(dataref(k,path) if path in m.cat['files'].get(k,{}) or s.startswith('d17a_') else None) or get_native(path,prov) or dataref(k,path)
     if not p:
      if candidate(s) or s.startswith('d17a_') or f.get((pos[0],'type'),'').lower()=='missile' or (pos[1].startswith(('station','datebased_')) and s not in ('gun','clean')):un.add(s)
      continue
     ab=read(p);af=fields(ab)
     if af.get(('general','type'),'').lower()!='missile':continue
     pool.add(s);h=sha(ab); tok=s+'@'+h; resolved[s].add(h);ident[tok].add(label)
     if tok not in items:
      items[tok]={'id':s,'hash':h,'label':[],'uses':[],'origins':[],'role':af.get(('general','targettype'),''),'mass':af.get(('general','mass'),''),'power':af.get(('warheaddata','power'),''),'points':af.get(('general','ammopoints'),''),'warhead':af.get(('warheaddata','warheadtype'),''),'mesh':af.get(('models','resourcesmesh'),''),'launched':af.get(('general','airlaunched'),''),'comment':next((i.strip('# ').strip() for i in decode(ab).splitlines()[:12] if i.startswith('# ') and len(i.strip())<60),'')}
     it=items[tok]
     if k not in it['uses']:it['uses'].append(k)
     if p[1] not in it['origins']:it['origins'].append(p[1])
  units[k]={'raw':raw,'kind':W[k]['kind'],'missiles':sorted(pool),'unresolved':sorted(un),'alias_unresolved':aliases.get(k,'')}
 for tok,it in items.items():it['label']=sorted(ident[tok]);it['shared']=sorted(shared[it['id']])
 (INPUT/'missile481_inventory.json').write_text(json.dumps({'units':units,'items':items},ensure_ascii=False))
 print('Units',len(units),'defs',len(items),'aliases unresolved',aliases,'unresolved',sorted(set.union(*(set(x['unresolved']) for x in units.values()))))
 print('name(s),mass,power,points,count,mesh')
 for it in sorted(items.values(),key=lambda x:x['label']):
  print(','.join(it['label']),it['mass'],it['power'],it['points'],len(it['uses']),it['mesh'])
