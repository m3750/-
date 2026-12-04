"""Static integration run against originals, with optional save/reload and dependency failure cases."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,json,sys
from audit import ROOT,INPUT,W,m,native,read
sys.path.insert(0,str(ROOT/'pack/tools'))
from baseline import tuned
from locale_ini import decode,layout
import repair,transaction

spec=json.loads((ROOT/'pack/tools/rules.json').read_bytes())
def snapshot(path):
    return {f.relative_to(path).as_posix():repair.sha(f) for f in path.rglob('*') if f.is_file()}
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(b)
def entries(path):
    return [row for row in csv.reader(decode(path.read_bytes())[0].splitlines(),delimiter='\t') if len(row)>1]
def tracking(p):
    return [(r[0],r[1],r[2]) for r in entries(p) if len(r)==3]
with TemporaryDirectory() as tmp:
    root=Path(tmp);mod=root/'steamapps/common/Sea Power/Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin'
    providers=root/'steamapps/workshop/content/1286220'
    before=[]
    intake=[];package=[];rows=[]
    dll=Path(sys.argv[2]);assert repair.sha(dll) in spec['builds']
    write(mod/'SeaPower.UnitUnlock.dll',dll.read_bytes())
    for uid,rec in spec['units'].items():
        data=tuned(m.ini(uid),W[uid]['edits']); assert repair.sha(data)==rec['before']
        row=m.reg[uid].copy();row[8]=rec['before']
        rows.append('\t'.join(row));intake.append('\t'.join([uid,rec['path'],rec['before']]))
        for prefix in ('',repair.INTAKE):
            write(mod/(prefix+rec['path']),data)
            package.append(prefix+rec['path']+'\t'+rec['before'])
    for key,r in spec['rounds'].items():
        rel='ammunition/'+r['original']+'.ini'
        if r['providers']:
            for sid in r['providers']:write(providers/sid/rel,read(native[rel][sid]))
        else:
            for prefix in ('',repair.INTAKE):write(mod/(prefix+rel),m.source.read(r['before']))
    # Another country uses the same original ID. Its unit and global round must survive unchanged.
    write(mod/'vessels/other_country.ini',b'[WeaponSystem1]\nType=Missile\nAmmunition=plaaf_yj-83\n')
    base='components/base/DCM_UnitUnlock_Kotlin/'
    for lang in ('ko','en'):
        rel='language_'+lang+'/ammunition_names.ini';write(mod/rel,m.base.read(base+rel))
    for target,contents in [('dcm90_registry.tsv',['DCM90-ROSTER-1']+rows),('dcm90_intake/base_registry.tsv',rows),('dcm90_intake/candidates.tsv',rows),('dcm90_intake/files.tsv',intake),('dcm90_package.tsv',package)]:
        write(mod/target,('\r\n'.join(contents)+'\r\n').encode('utf-8-sig'))
    state=root/'journal';initial=snapshot(mod);supply=snapshot(providers)
    check=transaction.run('check',mod,state);assert snapshot(mod)==initial
    print('사전 검사',check[:2])
    result=transaction.run('apply',mod,state);print('적용',result[:2])
    for uid,u in spec['units'].items():
        for prefix in ('',repair.INTAKE):
            assert repair.sha(mod/(prefix+u['path']))==u['after']
        for key in u['map'].values():
            r=spec['rounds'][key]
            for prefix in ('',repair.INTAKE):
                target=mod/(prefix+'ammunition/'+key+'.ini')
                assert repair.sha(target)==r['after']
                slots=layout(decode(target.read_bytes())[0])[1]
                for sec,k,old,new in r['edits']:assert slots[sec.lower(),k.lower()][0][-1]==new
            for lang in ('en','ko'):
                slots=layout(decode((mod/('language_'+lang+'/ammunition_names.ini')).read_bytes())[0])[1]
                assert slots['ammunitionnames',key][0][-1]
    for db in ('dcm90_registry.tsv','dcm90_intake/candidates.tsv','dcm90_intake/base_registry.tsv'):
        for r in entries(mod/db):assert spec['units'][r[0]]['after']==r[8]
    for uid,path,h in tracking(mod/'dcm90_intake/files.tsv'):
        assert repair.sha(mod/(repair.INTAKE+path))==h
    for r in entries(mod/'dcm90_package.tsv'):
        assert repair.sha(mod/r[0])==r[1]
    assert ('vessels/other_country.ini',initial['vessels/other_country.ini']) in snapshot(mod).items()
    assert snapshot(providers)==supply
    applied=snapshot(mod)
    assert '0개' in transaction.run('apply',mod,state)[0] and snapshot(mod)==applied
    transaction.run('undo',mod,state);assert snapshot(mod)==initial and snapshot(providers)==supply
    print('두 번 적용, 비변경 대상, 활성·후보 등록 지문, 한·영 탄명, 원상복원 통과')
    kd=next(r for r in spec['rounds'].values() if r['name']=='KD-88')
    provider=providers/kd['providers'][0]/'ammunition/plaaf_kd-88.ini';original=provider.read_bytes()
    provider.write_bytes(original+b'\n# edited')
    changes,notes,_=repair.assemble(mod)
    assert any('d9_review_1582_plaaf_jh7a' in n for n in notes)
    assert not any('d9_review_1582_plaaf_jh7a' in n for n in changes)
    provider.write_bytes(original)
    # A failure after the first destination must resume from the journal.
    atomic=transaction.atomic;count=[0]
    def fail_once(p,data):
        if p.is_relative_to(mod):
            count[0]+=1
            if count[0]==2:raise OSError('simulated interruption')
        return atomic(p,data)
    transaction.atomic=fail_once
    try:
        try:transaction.run('apply',mod,state)
        except OSError:pass
        else:raise AssertionError('missing simulated interruption')
    finally:transaction.atomic=atomic
    transaction.run('apply',mod,state); assert snapshot(mod)==applied
    transaction.run('undo',mod,state);assert snapshot(mod)==initial
    target=next(iter(spec['units'].values()))['path']
    write(mod/target,(mod/target).read_bytes()+b'\n# customer edit')
    changes,notes,_=repair.assemble(mod)
    assert target not in changes and any('다른 버전' in n for n in notes)
    write(mod/'SeaPower.UnitUnlock.dll',b'unrecognized version')
    try:repair.assemble(mod)
    except ValueError:pass
    else:raise AssertionError('unexpected DLL accepted')
    print('공급 파일 누락·수정, 개별 유닛 수정 보존, 중단 후 재개, 미지원 DLL 검증 통과')
