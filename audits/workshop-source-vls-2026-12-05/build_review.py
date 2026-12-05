"""Build the first-batch Korean unit texts and cross-check the two user-supplied archives."""
import argparse
import csv
import hashlib
import io
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
IDENTITIES = {'swe','fin','pol','sov','san','saaf'}
FLIGHTS = {
 'Soviet Air Force':'소련 공군','Soviet Naval Aviation':'소련 해군항공대',
 'Naval Aviation':'해군항공대','Iraqi Air Force':'이라크 공군','Polish Army Aviation':'폴란드 육군항공대',
 "Vietnam People's Air Force 933rd Regiment":'베트남 인민공군 제933연대',
 "Vietnam People's Air Force":'베트남 인민공군','Egyptian Air Force':'이집트 공군',
 'Czechoslovak Air Force':'체코슬로바키아 공군','Polish Air Force':'폴란드 공군',
 'GDR Air Force':'동독 공군','PLA Air Force':'중국 인민해방군 공군',
 'Algerian Air Force':'알제리 공군',"Korean People's Army Air Force":'북한 공군',
 'Indonesian Navy (ALRI)':'인도네시아 해군 (ALRI)','Long-Range Aviation':'장거리항공대',
 'Hungarian Air Force':'헝가리 공군','Bulgarian Air Force':'불가리아 공군',
 'Romanian Air Force':'루마니아 공군','Syrian Air Force':'시리아 공군',
 'Polish Navy':'폴란드 해군','Volksmarine':'동독 인민해군','Egypt':'이집트',
 'Soviet Air Defence Forces':'소련 방공군','camouflage (what-if)':'[IF] 위장 도장',
 'East German Air Force (JG-3)':'동독 공군 제3전투비행단',
 '/ S-105 Czechoslovak Air Force':'/ S-105 체코슬로바키아 공군',
 'Polish Air Force (stand-in for the MiG-19P/PM)':'폴란드 공군 (MiG-19P/PM 대역)',
 'Libyan Arab Air Force':'리비아 공군','F 6 Västgöta flygflottilj':'스웨덴 제6비행단',
 'Målflygdivisionen':'스웨덴 표적비행대','121. jaktflygdivisionen Ludvig Röd F 12 Kalmar':'스웨덴 제12비행단 제121전투비행대',
 'F16 Upplands flygflottilj':'스웨덴 제16비행단','HävLLv 11':'핀란드 제11전투비행대','HävLLv 21':'핀란드 제21전투비행대',
}
SHIPS = {'Amatola':'아마톨라','Isandlwana':'이산들와나','Spioenkop':'스피온콥','Mendi':'멘디',
         'Lucas Majozi':'루카스 마조지','Sidi Barrani':'시디 바라니','El Wak':'엘 와크','El Alamein':'엘 알라메인'}
NATO = {'Beagle':'비글','Bison-A':'바이슨-A','Farmer-C':'파머-C','Blinder-A':'블라인더-A',
        'Blinder-B':'블라인더-B','Blinder-C':'블라인더-C','Blinder-E':'블라인더-E',
        'Firebar':'파이어바','Brewer-E':'브루어-E'}


def records(z, name):
    with z.open(name) as f:
        return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')))


def sections(raw):
    result = defaultdict(dict)
    current = ''
    for line in raw.decode('utf-8-sig').splitlines():
        line=line.split('//',1)[0].strip()
        m=re.match(r'^\[([^\]]+)\]',line)
        if m:
            current=m[1]
        elif '=' in line and not line.startswith(('#',';')):
            key,value=line.split('=',1)
            result[current][key.strip()] = value.strip()
    return result


def display(key,value,entry):
    name, short, role, desc = entry
    if key=='Type': return role
    if key=='Default': return name+','+short
    if key=='DefaultDescription': return desc
    full,sep,abbr=value.partition(',')
    if key=='NatoDefault':
        return ' '.join(NATO.get(w,w) for w in full.split()) + sep + abbr
    if key.startswith('Variant') and abbr in SHIPS:
        return SHIPS[abbr]+' '+full.split()[-1]+','+SHIPS[abbr]
    if key.startswith('Squadron'):
        if full.startswith('22 Sqn SAAF - '):
            return '남아공 공군 제22비행대 '+abbr+'호기,'+abbr
        if full==abbr:
            return name+','+short
        for old, new in sorted(FLIGHTS.items(),key=lambda pair:-len(pair[0])):
            if full.endswith(' '+old):
                return new+' '+full[:-len(old)].strip()+sep+abbr
    raise ValueError('번역 대조가 필요한 표시 항목: '+key+' '+value)


def build(source, scan, out):
    out.mkdir(parents=True,exist_ok=True)
    texts={}
    for line in (HERE/'local_names.tsv').read_text(encoding='utf-8').splitlines():
        uid,*fields=line.split('\t')
        assert len(fields)==4 and uid not in texts
        texts[uid]=fields
    groups={'aircraft':{},'vessel':{}}
    audit=[]
    with ZipFile(source) as z, ZipFile(scan) as inventory:
        rows=records(z,'수집기록.csv')
        for row in rows:
            if row['현재 SHA256']:
                digest=hashlib.sha256(z.read(row['자료 이름'])).hexdigest()
                if digest!=row['현재 SHA256']:
                    raise ValueError('수집 해시 불일치')
        filelist=records(inventory,'파일목록.csv')
        paths={(r['창작마당 ID'],r['모드 내 경로'].lower()) for r in filelist}
        srcpaths=set(z.namelist())
        ko_keys=set()
        for n in sorted(srcpaths):
            p=PurePosixPath(n)
            if p.parent.name!='language_en' or not p.name.endswith(('aircraft_names.ini','vessel_names.ini')): continue
            kind='aircraft' if 'aircraft_names' in p.name else 'vessel'
            for key,values in sections(z.read(n)).items():
                if key not in texts: continue
                if key in ko_keys: raise ValueError('중복 번역 키 '+key)
                ko_keys.add(key)
                groups[kind][key]={field:display(field,value,texts[key]) for field,value in values.items()}
                base='/'.join(p.parts[:2])+'/'
                folder='aircraft/' if kind=='aircraft' else 'vessels/'
                unit=sections(z.read(base+folder+key+'.ini'))
                sidecar=base+folder+key+('_squadrons.ini' if kind=='aircraft' else '_variants.ini')
                variant=sections(z.read(sidecar))
                lang_omitted=sorted(set(k for k in variant if re.fullmatch(r'(Squadron|Variant)\d+',k))-set(values))
                models=[]
                for d in unit.values():
                    if d.get('ResourcesRoot') and d.get('ResourcesFolder'):
                        models.append((d['ResourcesFolder'].rstrip('/')+'/'+d['ResourcesRoot']).lstrip('/'))
                profiles=[n for n in sorted(srcpaths) if '/ui/profiles/' in n and PurePosixPath(n).stem==key]
                audit.append((key,texts[key][0],p.parts[1],unit['General'].get('UnitType',''),len(values),
                              ' | '.join(models),' | '.join('목록 일치' if (p.parts[1],m.lower()) in paths else '추가 대조' for m in models),
                              ' | '.join(profiles),' | '.join(lang_omitted)))
        if set(texts)!=ko_keys: raise ValueError('번역 누락 '+str(texts.keys()-ko_keys))
    (out/'language_ko').mkdir(exist_ok=True)
    for kind,data in groups.items():
        lines=['#!extend language_ko/'+kind+'_names.ini','']
        for uid,values in sorted(data.items()):
            lines+=['['+uid+']',*(k+'='+v for k,v in values.items()),'']
        (out/'language_ko'/('dcm90_batch1_'+kind+'_names.ini')).write_bytes(('\r\n'.join(lines)+'\r\n').encode('utf-8'))
    with (out/'unit_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['유닛 키','한국어 이름','Workshop ID','게임 유닛 종류','원본 표시 항목 수','지정한 모델','모델 파일 목록 대조','수집된 같은 키 미리보기','형식·편제 표시 이름 누락'])
        writer.writerows(sorted(audit))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path);p.add_argument('scan',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    build(args.sources,args.scan,args.output)
