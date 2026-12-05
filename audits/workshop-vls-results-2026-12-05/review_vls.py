"""Audit Sea Power workshop INI references in a VLS_점검결과 ZIP. No installation writes."""
import argparse
import csv
import io
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

LABELS = {
    '3403905257':'아이오와', '3407755676':'리틀록', '3818860120':'버지니아',
    '3819840406':'올리버 해저드 페리', '3821628629':'롱비치', '3821876495':'키드',
    '3826293760':'캘리포니아', '3830553463':'타라와', '3833402065':'알래스카',
    '3837988069':'머핸', '3839080806':'기어링', '3840680884':'녹스', '3842112993':'애덤스',
}


def expanded_lines(text):
    variables=None
    block=[]
    for line in text.splitlines():
        clean=line.strip()
        if clean.startswith('#!repeat '):
            if variables is not None:
                raise ValueError('중첩 repeat 형식 추가 검토')
            variables={k:v.split('|') for k,v in (term.split('=',1) for term in clean.split()[1:])}
            block=[]
        elif clean=='#!end' and variables is not None:
            for i in range(max(map(len,variables.values()))):
                for item in block:
                    yield re.sub(r'\{(\w+)\}',lambda m:variables[m[1]][i] if m[1] in variables and i<len(variables[m[1]]) else m[0],item)
            variables=None
        elif variables is not None:
            block.append(line)
        else:
            yield line
    if variables is not None:
        raise ValueError('repeat 닫기 누락')


def parse(data):
    sections={}
    current=None
    for line in expanded_lines(data.decode('utf-8-sig')):
        clean=line.split('//',1)[0].split('#',1)[0].strip()
        header=re.match(r'^\[([^\]]+)\]',clean)
        if header:
            current=sections.setdefault(header[1].strip(),{})
        elif current is not None and '=' in clean:
            key,value=clean.split('=',1)
            current[key.strip().lower()]=value.strip()
    return sections


def grid(section):
    doors=[]
    vents=set()
    for key in section:
        if not re.fullmatch(r'containergrid\d+',key): continue
        first=int(section.get(key+'_firstmodule',1))
        modules=int(section[key+'_modules'])
        cells=int(section[key+'_cellspermodule'])
        skip={val.strip() for val in section.get(key+'_skip','').split(',')}
        for module in range(first, first+modules):
            for cell in range(1,cells+1):
                args={'module':module,'cell':cell}
                door=section[key+'_hatchpattern'].format(**args)
                if door not in skip:
                    doors.append(door)
                    if key+'_ventpattern' in section:
                        vents.add(section[key+'_ventpattern'].format(**args))
    return doors,vents


def counter(value):
    if value is None: return [None]
    bounds=value.split('-')
    return range(int(bounds[0]),int(bounds[-1])+1)


def animation_names(sections):
    names=set()
    for key,fields in sections.items():
        if not key.lower().startswith('animationtemplate'): continue
        if not all(fields.get(p) in sections for p in ('opensequence','closesequence')): continue
        for a in counter(fields.get('countera')):
            for b in counter(fields.get('counterb')):
                names.add(fields['namepattern'].format(a=a,b=b))
    return names


def write_table(dest,name,header,items):
    with (dest/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        writer.writerows(items)


def review(archive_path, dest):
    dest.mkdir(parents=True,exist_ok=True)
    details=[]
    ships=[]
    with ZipFile(archive_path) as z:
        if z.testzip(): raise ValueError('손상된 ZIP')
        with z.open('VLS_참조점검.csv') as f:
            scanned=list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))
        used=set()
        for path in sorted(z.namelist()):
            p=PurePosixPath(path)
            if p.parent.name!='vessels' or not p.stem.endswith('_(vls)'): continue
            root='/'.join(p.parts[:2])
            source=p.parts[1]
            label=LABELS.get(source,p.stem)
            data=z.read(path)
            uneven_repeats=[]
            for line in data.decode('utf-8-sig').splitlines():
                if line.strip().startswith('#!repeat '):
                    bins=[term.split('=',1)[1].split('|') for term in line.split()[1:]]
                    if len(set(map(len,bins)))>1: uneven_repeats.append(line)
            ship=parse(data)
            lookup={k.lower():v for k,v in ship.items()}
            animations=lookup['animations']
            refs={v.lower() for k,v in animations.items() if re.fullmatch(r'animationfile_\d+',k)}
            actual=[n for n in z.namelist() if n.startswith(root+'/animations/') and PurePosixPath(n).stem.lower() in refs]
            anim=set()
            for n in actual: anim.update(animation_names(parse(z.read(n))))
            attachments={v for section in ship.values() for k,v in section.items() if k.startswith('submodel') and re.fullmatch(r'VLS_\w+',v,re.I)}
            findings=set()
            scanned_ship=[r for r in scanned if r['출처']==root and r['함정 키']==p.stem]
            candidates={k for k,v in lookup.items() if re.fullmatch(r'weaponsystem\d+',k) and v.get('systemname','').lower() in ('mk41','mk41short')}
            if candidates!={r['게임 무장 슬롯'] for r in scanned_ship} or len(scanned_ship)!=len(candidates):
                raise ValueError('점검 결과와 원본 슬롯 불일치 '+path)
            for row in scanned_ship:
                slot=row['게임 무장 슬롯']
                used.add((root,p.stem,slot))
                section=lookup[slot]
                ns=int(lookup['sensorsystems']['numberofsensorsystems'])
                sensors=[name.strip().lower() for k in ('associatedsensors','associatedsearchsensors') for name in section.get(k,'').split(',') if name.strip()]
                missing=[name for name in sensors if name not in lookup or not re.fullmatch(r'sensorsystem\d+',name) or not 1<=int(name[12:])<=ns]
                mag=lookup[section['associatedmagazine'].lower()]
                ammo={int(k[10:]):v for k,v in mag.items() if re.fullmatch(r'ammunition\d+',k)}
                types=int(mag['numberofammunitiontypes'])
                total=sum(int(mag['ammunition%d_count'%i]) for i in ammo)
                count=int(section['numberofcontainers'])
                hatches,vents=grid(section)
                flags=[]
                if uneven_repeats: flags.append('모델 반복 변수 길이 차이 · 해석 확인')
                if set(ammo)!=set(range(1,types+1)): flags.append('탄종 수 선언 불일치')
                if count!=len(hatches): flags.append('셀 수 선언과 배치 불일치')
                if missing: flags.append('센서 참조 확인')
                names=set(hatches)|vents
                model_miss=names-set(ship)
                attach_miss=names-attachments
                if model_miss or attach_miss: flags.append('모델 이름 연결 확인')
                explicit={int(m[1]):v for k,v in section.items() if (m:=re.fullmatch(r'container(\d+)_hatch1',k))}
                if explicit and (set(explicit)!=set(range(1,count+1)) or set(explicit.values())!=set(hatches)):
                    flags.append('개별 해치와 격자 차이')
                if len(hatches)!=len(set(hatches)): flags.append('해치 이름 중복')
                if not actual: flags.append('외부 애니메이션 본문 미수집')
                elif names-anim: flags.append('애니메이션 이름 추가 대조')
                if not row['시스템 정의 출처'] or ('기본 참조 일치'!=row['파일 판정'] and '탄종 수 선언 확인' not in row['파일 판정']):
                    flags.append('로컬 참조 확인')
                for flag in flags: findings.add(flag)
                details.append([label,source,p.stem,slot,section['systemname'],row['시스템 정의 출처'],types,len(ammo),
                    total,count,len(hatches),len(explicit),len(model_miss),len(attach_miss),len(names-anim) if actual else '',
                    ', '.join(missing),', '.join(flags) or '검사 범위 일치'])
            ships.append((label,source,p.stem,len(scanned_ship),' / '.join(sorted(findings)) or '검사 범위 일치'))
        if len(used)!=len(scanned): raise ValueError('처리하지 못한 원본 점검 행')
    write_table(dest,'함별_요약.csv',['함급','창작마당 ID','유닛 키','VLS 무장 슬롯 수','파일 검수'],ships)
    write_table(dest,'VLS_슬롯별_검수.csv',['함급','창작마당 ID','유닛 키','게임 슬롯','시스템','시스템 정의 출처','선언 탄종 수','실제 탄종 수',
        '게임 탄약 합계','선언 셀 수','배치 해치 수','개별 해치 항목 수','모델 절 누락','하위모델 참조 누락','애니메이션 미연결 이름 수',
        '누락 센서 참조','파일 검수'],details)
    print('함정',len(ships),'슬롯',len(details),dict(Counter(r[-1] for r in details)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    review(args.result,args.output)
