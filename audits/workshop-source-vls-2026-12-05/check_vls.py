"""Read Sea Power INIs and check game data references for the selected Workshop units."""
import argparse
import csv
import io
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from steam_paths import locate, steam_locations

HERE = Path(__file__).resolve().parent
TARGETS_FILE = HERE / 'vls_targets.csv'


def textfile(path):
    data=path.read_bytes()
    for encoding in ('utf-8-sig','cp1252','latin-1'):
        try: return data.decode(encoding)
        except UnicodeDecodeError: continue


def parse(path):
    sections=defaultdict(dict)
    section=''
    for line in textfile(path).splitlines():
        line=line.split('//',1)[0].strip()
        match=re.match(r'^\[([^\]]+)\]',line)
        if match: section=match[1].strip().casefold()
        elif '=' in line and not line.startswith(('#',';')):
            field,value=line.split('=',1)
            sections[section][field.strip().casefold()]=value.split(' #',1)[0].strip()
    return sections


def references(pools):
    systems=defaultdict(list)
    ammo=defaultdict(set)
    for label,root in pools:
        for p in (root/'systems').glob('*.ini'):
            if p.name.casefold() != 'weapons.ini':
                with p.open('rb') as stream:
                    directive=stream.read(1024).decode('utf-8-sig',errors='replace')
                if not re.search(r'^#!extend\s+systems[/\\]weapons\.ini\s*$',directive,re.M|re.I):
                    continue
            for name,values in parse(p).items():
                systems[name].append((label,values.get('moduletype','').casefold()))
        for p in (root/'ammunition').glob('*.ini'):
            ammo[p.stem.casefold()].add(label)
    return systems,ammo


def number(value):
    try: return int(value)
    except (ValueError,TypeError): return None


def check(ship,systems,ammo):
    ini=parse(ship)
    results=[]
    maximum=number(ini.get('weaponsystems',{}).get('numberofweaponsystems'))
    for name,mount in ini.items():
        index=re.fullmatch(r'weaponsystem(\d+)',name)
        if not index: continue
        system=mount.get('systemname','').casefold()
        is_vls=any('vls' in module for _,module in systems.get(system,()))
        if not is_vls and not re.search(r'vls|mk[\s_-]*41',system): continue
        issues=[]
        if maximum is None or not 1<=int(index[1])<=maximum: issues.append('무장 수 선언 확인')
        if not systems.get(system): issues.append('지정한 시스템 정의 추가 대조')
        mags=[v.strip().casefold() for v in mount.get('associatedmagazine','').split(',') if v.strip()]
        links=[]
        if not mags: issues.append('탄창 지정 방식 확인')
        for mag in mags:
            if mag not in ini:
                issues.append(mag+' 탄창 절 없음')
                continue
            rows=ini[mag]
            configured=number(rows.get('numberofammunitiontypes'))
            slots=[(k,v) for k,v in rows.items() if re.fullmatch(r'ammunition\d+',k)]
            if not slots: issues.append(mag+' 탄종 항목 확인')
            if configured is not None and set(k for k,_ in slots)!={'ammunition'+str(i) for i in range(1,configured+1)}:
                issues.append(mag+' 탄종 수 선언 확인')
            for slot,ammo_key in slots:
                key=ammo_key.casefold()
                count=number(rows.get(slot+'_count'))
                if count is None or count<=0: issues.append(mag+' 탄수 확인')
                if key not in ammo: issues.append(key+' 탄약 파일 추가 대조')
                links.append(mag+' → '+ammo_key+' ×'+str(count if count is not None else '?'))
        results.append((name,system,' | '.join(sorted({source for source,_ in systems.get(system,())})),
                        ' | '.join(links),' / '.join(dict.fromkeys(issues)) or '기본 참조 일치'))
    return results or [('','','','','자동 식별 없음 · 원본 대조 필요')]


def game_roots(workshops,libraries):
    roots=[]
    apps=[p.parent.parent.parent for p in workshops]+[p/'steamapps' for p in libraries]
    for directory in apps:
        name='Sea Power'
        manifest=directory/'appmanifest_1286220.acf'
        if manifest.is_file():
            match=re.search(r'"installdir"\s*"([^"]+)"',textfile(manifest))
            if match and Path(match[1]).name==match[1] and match[1] not in {'.','..'}: name=match[1]
        path=directory/'common'/name/'Sea Power_Data'/'StreamingAssets'
        if path.is_dir() and path.resolve() not in roots: roots.append(path.resolve())
    return roots


def csv_bytes(header,rows):
    stream=io.StringIO(newline='')
    w=csv.writer(stream); w.writerow(header); w.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def run(workshops,libraries,output):
    with TARGETS_FILE.open(encoding='utf-8-sig',newline='') as f:
        targets=list(csv.DictReader(f))
    base=[]
    for i,assets in enumerate(game_roots(workshops,libraries),1):
        for mod in ('original','DCM_UnitUnlock_Kotlin'):
            if (assets/mod).is_dir(): base.append((mod+'-'+str(i),assets/mod))
    base_systems,base_ammo=references(base)
    report=[]; included=set()
    with ZipFile(output,'x',ZIP_DEFLATED) as archive:
        for target in targets:
            wid,key=target['Workshop ID'],target['유닛 키']
            found=False
            for i,root in enumerate(workshops,1):
                folder=root/wid
                ship=folder/'vessels'/(key+'.ini')
                if not ship.is_file(): continue
                found=True
                label='Steam-'+str(i)+'/'+wid
                # A system definition may be supplied by a different active mod. Only
                # the selected package and the two known base folders are evidence here.
                try:
                    systems,ammo=references([(label,folder)])
                    for ref,occurrences in base_systems.items(): systems[ref].extend(occurrences)
                    for ref,labels in base_ammo.items(): ammo[ref].update(labels)
                    for row in check(ship,systems,ammo): report.append((label,key,*row))
                    paths=[folder/'_info.ini',ship,ship.with_name(key+'_variants.ini')]
                    for directory in ('systems','ammunition','animations','language_en','language_ko'):
                        paths.extend(sorted((folder/directory).glob('*.ini')))
                    for p in paths:
                        if not p.is_file() or folder.resolve() not in p.resolve().parents: continue
                        name=label+'/'+p.relative_to(folder).as_posix()
                        if name in included: continue
                        if p.stat().st_size>4*1024*1024:
                            report.append((label,key,'','','','','큰 파일 수집 생략 '+p.name)); continue
                        archive.write(p,name)
                        included.add(name)
                except (OSError,UnicodeError) as err:
                    report.append((label,key,'','','','','읽기 실패 '+type(err).__name__))
            if not found: report.append((wid,key,'','','','','이 설치 경로에 없음'))
        archive.writestr('VLS_참조점검.csv',csv_bytes(['출처','함정 키','게임 무장 슬롯','시스템 ID','시스템 정의 출처','탄창·탄종','파일 판정'],report))
    print('확인한 파일',len(included),'개 / 첨부할 결과:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workshop',action='append',type=Path)
    args=parser.parse_args()
    libraries=steam_locations()
    roots=locate(args.workshop or libraries)
    if not roots and not args.workshop: roots=locate([input('Steam 라이브러리 또는 1286220 폴더 경로\n> ')])
    if not roots: parser.error('Sea Power 창작마당 폴더를 확인해 주세요.')
    run(roots,libraries,HERE/('VLS_점검결과_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.zip'))
