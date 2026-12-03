"""Cross-check adjacent, archived group audits. Usage: python midpoint.py <checkpoints> <output>"""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def table(z, name):
    return list(csv.DictReader(io.StringIO(z.read('results/'+name+'.csv').decode('utf-8-sig'))))


def write_csv(root,name,header,rows):
    with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main(source, out):
    out.mkdir(parents=True,exist_ok=True)
    previous=None
    units=set()
    ordinals=[]
    keys=set()
    files={}
    media=defaultdict(set)
    groups=[]
    targets=[]
    for group in (14,15,16):
        archive=source/f'DCM90s_Group{group}_Checkpoint.zip'
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            checks=json.loads(z.read('sha256.json'))
            assert set(z.namelist())==set(checks)|{'sha256.json'}
            assert all(digest(z.read(k))==v for k,v in checks.items())
            summary=json.loads(z.read('results/result.json'))
            resume=json.loads(z.read('resume.json'))
            rows=table(z,'units')
            if previous:
                old,prior_resume=previous
                assert old==summary['이전기록'] and prior_resume['master_sha256']==resume['master_sha256']
                assert str(prior_resume['next_ordinal'])==rows[0]['순번'] and prior_resume['next_id']==rows[0]['설치ID']
            previous=(digest(archive.read_bytes()),resume)
            for row in rows:
                uid=row['설치ID']
                assert uid not in units
                units.add(uid)
                ordinals.append(int(row['순번']))
            for row in table(z,'translation_changes'):
                key=row['언어표'],row['섹션'],row['키']
                assert key not in keys and row['설치ID'] in units
                keys.add(key)
            for name in z.namelist():
                if name.startswith('results/review/') and name.endswith('.ini'):
                    key=name.removeprefix('results/review/').casefold()
                    value=digest(z.read(name))
                    if key in files and files[key]!=value:
                        raise ValueError('서로 다른 작업본이 같은 경로를 사용함 '+key)
                    files[key]=value
            for row in table(z,'media_evidence'):
                if row['검사 종류']=='텍스처':
                    key=row['값'].replace(chr(92),'/').casefold()
                    media[key].add((group,int(row['순번']),row['설치ID']))
            variants=table(z,'preview_entries')
            assert len(variants)==summary['편대·변형']
            groups.append({'group':group,'units':len(rows),'matching_ini':summary['유닛INI설치일치'],
                           'translations':summary['번역변경'],'base_preview':sum('디코딩' in r['미리보기'] for r in rows),
                           'variants':len(variants),'variant_preview':sum('디코딩' in r['설치 검사'] for r in variants)})
            with zipfile.ZipFile(io.BytesIO(z.read('inputs.zip'))) as inputs:
                manifest=json.loads(inputs.read('manifest.json'))
            ownership={r['id']:r for r in manifest['rows']}
            for uid,path,verdict in manifest['pc']['공급파일'][1:]:
                if verdict not in ('없음','기준과 다름'):continue
                unit=ownership[uid]
                key=unit['provider']+'/'+path.casefold()
                sources=manifest['assets'].get(key,{}).get('all_exact',[])
                hashes=manifest['versions'].get(path,{}).get('saved',{})
                targets.append(dict(group=group,ordinal=unit['n'],unit=uid,path=path,
                                    previous=verdict,sources=sources,versions=hashes))
    assert ordinals==list(range(651,801))
    shared=[(path,len(hits),' | '.join(f'{g}그룹 {n} {uid}' for g,n,uid in sorted(hits)))
            for path,hits in sorted(media.items()) if len(hits)>1]
    write_csv(out,'shared_textures.csv',['참조 경로','사용 유닛 수','그룹·순번·설치ID'],shared)
    stats=dict(groups=groups,unique_units=len(units),translation_keys=len(keys),review_ini_paths=len(files),
               duplicate_texture_paths=len(shared),pc_file_targets=len(targets),remaining=1708-ordinals[-1])
    for name,value in [('midpoint.json',stats),('pc_targets.json',targets)]:
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(stats,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    main(args.checkpoints,args.output)
