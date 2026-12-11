"""Select groups when every roster variant maps to the same family of distinct numbered hull textures."""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

def loadcsv(path):
    with open(path,encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def choose(intake,root):
    rows=loadcsv(next(intake.glob('02*/balance_draft.csv')))
    groups=defaultdict(list)
    for row in rows:
        groups[row['nation'],row['class_name']].append(row)
    pools=[]
    for group in loadcsv(next(intake.glob('03*/ship_counts.csv'))):
        key=group['nation'],group['class_name']
        variants=groups[key]
        if len(variants)<2 or not group['real_built'] or group['planned'] and group['planned']!=group['real_built']:continue
        actual=int(group['real_built'])
        if actual<=0 or not group['source'].startswith('http'):continue
        if not any(int(group['prop_cap_'+str(year)] or 0)>0 for year in (1972,1985)):continue
        sets=[]
        for r in variants:
            path=root/'vessels'/(r['unit_id']+'_variants.ini')
            if not path.is_file():break
            body=path.read_text(errors='replace')
            hulls=re.findall(r'(?im)^HullnumberTexture\s*=\s*([^\s;/]+)',body)
            # Exact numbered texture set required; skip default and reused generic textures.
            hulls={h.lower() for h in hulls if re.search(r'\d{2,}',h)}
            if len(hulls)!=actual:break
            sets.append(hulls)
        if len(sets)==len(variants) and all(hulls==sets[0] for hulls in sets):
            pools.append((group,variants))
    return pools

if __name__=='__main__':
    result=choose(Path(sys.argv[1]),Path(sys.argv[2]))
    with open(sys.argv[3],'w',encoding='utf-8') as out:
        for group,rows in result:
            print(group['nation'],group['class_name'],group['real_built'],len(rows),group['prop_cap_1972'],group['prop_cap_1985'])
            for year in (1972,1985):
                cap=int(group['prop_cap_'+str(year)] or 0)
                if cap<=0:continue
                members=','.join(row['unit_id'] for row in rows)
                for row in rows:
                    print(year,group['nation'],row['unit_id'],row['cur_cap'],cap,members,sep='\t',file=out)
