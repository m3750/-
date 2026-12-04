"""Rebuild Group 20 from the archived DCM90s releases and two Workshop inventories."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MASTER_HASH = '464b42eee64fd1a5fdd2452c8ec81f9a4ec2bff13df324307531c556c10b1150'
BOUNDARIES = ['d9_review_2122_usn_p-3c_late', 'd9_review_2198_wp_mig-21smt', 'd9_review_2209_wp_mig-23k']
PREFIX = 'components/base/DCM_UnitUnlock_Kotlin/'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('cp1252')

def ini(data, preserve_keys=False):
    blocks = defaultdict(dict)
    section = None
    for line in decode(data).splitlines():
        line = line.strip()
        if line.startswith('[') and ']' in line:
            section = line[1:line.index(']')].strip().lower()
            blocks[section]
        elif section and line and not line.startswith((';', '#', '//')) and '=' in line:
            k,v = line.split('=',1)
            key = k.strip() if preserve_keys else k.strip().lower()
            blocks[section][key] = v.strip()
    return blocks

def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'), newline='')))

def write_csv(path, header, records):
    with path.open('w', encoding='utf-8-sig', newline='') as out:
        w = csv.writer(out)
        w.writerow(header)
        w.writerows(records)

def member(z, suffix):
    path, = [n for n in z.namelist() if n.endswith('/'+suffix) or n == suffix]
    return z.read(path)

def nested(z, suffix):
    return ZipFile(io.BytesIO(member(z,suffix)))

def pack(directory, pattern):
    name, = directory.rglob(pattern)
    return ZipFile(name)

def tsv(data):
    return csv.reader(io.StringIO(decode(data)), delimiter='\t', quoting=csv.QUOTE_NONE)

def provider_index(paths, providers):
    entries = defaultdict(list)
    for path in sorted(paths):
        z = ZipFile(path)
        for row in rows(z.read('전체파일목록.csv')):
            mod, rel, h = row['Workshop ID'], row['상대 경로'], row['SHA256']
            if not h or (mod not in providers and not re.fullmatch(r'aircraft/[^/]+\.ini',rel,re.I)):
                continue
            name = '/'.join(['configs',row['라이브러리'],mod,rel])
            if name in z.NameToInfo:
                entries[mod,rel.casefold()].append((z,name,h))
    return entries

def source(entries, provider, rel):
    hits = entries.get((provider,rel.casefold()),[])
    if not hits:
        return None
    assert len({h for z,n,h in hits}) == 1, (provider,rel,'conflicting supply copies')
    z,n,h = hits[0]
    data = z.read(n)
    assert digest(data) == h, n
    return data,Path(z.filename).name+'!'+n

def load_inputs(directory, providers_dir):
    audit = pack(directory,'DCM90s_Group09_Checkpoint.zip')
    master = audit.read('source/01_units_1708.csv')
    assert digest(master) == MASTER_HASH
    all_rows = rows(master)
    assert len(all_rows) == len({r['설치ID'] for r in all_rows}) == 1708
    assert [all_rows[n]['설치ID'] for n in (950,999,1000)] == BOUNDARIES
    group = all_rows[950:1000]
    ids = {r['설치ID'] for r in group}
    recovery = pack(directory,'DCM90s_OfflineRecovery_Windows.zip')
    catalog = {r['설치ID']:r for r in rows(member(recovery,'catalog/catalog_clean.csv')) if r['설치ID'] in ids}
    research = pack(directory,'DCM90s_v4.7.0_Research.zip')
    release = json.loads(member(research,'catalog.json'))
    allowed = set(json.loads(member(research,'campaign_policy.json'))['allow'])
    assert ids <= allowed
    blobs = nested(research,'source.zip')
    original = nested(research,'Base_v44.zip')
    base = nested(original,'Base.zip')
    registry = defaultdict(list)
    for name, offset in ((PREFIX+'dcm90_registry.tsv',0),('payload/roster.tsv',4)):
        for fields in tsv(base.read(name)):
            row = fields[offset:]
            if len(row)==10 and row[0] in ids:
                registry[row[0]].append(row)
    assert set(registry)==set(catalog)==ids
    labels = defaultdict(dict)
    lang_paths = {}
    def set_keys(uid, values, path):
        if uid in ids:
            for key,value in values.items():
                if value.strip():
                    labels[uid][key.lower()] = value.strip()
                    lang_paths[uid,key.lower()] = path
    for kind in ('aircraft','vessel'):
        name=PREFIX+'language_ko/'+kind+'_names.ini'
        for uid,fields in ini(base.read(name)).items():
            set_keys(uid,fields,'Base.zip!'+name)
    for uid in ids:
        name='payload/names/'+uid+'.ko'
        if name in base.NameToInfo:
            set_keys(uid,ini(base.read(name))[uid],'Base.zip!'+name)
    for name in ('tools/group1/payload/names.tsv','tools/ships/payload/names_ko.tsv'):
        for line,fields in enumerate(tsv(original.read(name)),1):
            if len(fields)==4 and fields[0]=='ko':
                fields=fields[1:]
            if len(fields)==3:
                set_keys(fields[0],{fields[1]:fields[2]},f'Base_v44.zip!{name}#{line}')
    restoration=json.loads(member(research,'restoration/ships.json'))
    assert not ids.intersection(restoration['units'])
    for uid,fields in restoration['names']['ko'].items():
        set_keys(uid,fields,'restoration/ships.json')
    classes={}
    for filename in ('DCM90s_v4.7.1_UnitFix.zip','DCM90s_v4.7.2_FleetFix.zip'):
        fix = json.loads(member(pack(directory,filename),'manifest.json'))
        for k in ('vessel_names','aircraft_names'):
            for uid,fields in fix['names'].get(k,{}).items():
                set_keys(uid,fields,filename+'!manifest.json/names/'+k)
        classes.update(fix['names']['unit_class_names']['displayclassnames'])
    sources=provider_index(providers_dir.rglob('*구독자료_결과*.zip'),{c['공급모드'] for c in catalog.values()})
    pc = pack(directory,'DCM90s_Result_f8h8uael.zip')
    reports=defaultdict(lambda:defaultdict(list))
    for n in pc.namelist():
        if n.startswith('검사후/') and n.endswith('.csv'):
            for r in rows(pc.read(n)):
                if r.get('등록 ID') in ids:
                    reports[PurePosixPath(n).stem][r['등록 ID']].append(r)
    return group,catalog,release,blobs,registry,labels,lang_paths,classes,sources,reports

def localization(directory):
    research = pack(directory,'DCM90s_v4.7.0_Research.zip')
    outer = nested(research,'Base_v44.zip')
    base = nested(outer,'Base.zip')
    by_kind = {}
    for kind,sec in [('systemgroups','systemnames'),('ammunition_names','ammunitionnames'),('unit_class_names','displayclassnames')]:
        fields=ini(base.read(PREFIX+'language_ko/'+kind+'.ini'))[sec]
        by_kind[kind]=fields.copy()
        for filename in ('DCM90s_v4.7.1_UnitFix.zip','DCM90s_v4.7.2_FleetFix.zip'):
            changes=json.loads(member(pack(directory,filename),'manifest.json'))['names'].get(kind,{})
            by_kind[kind].update({k.lower():v for k,v in changes.get(sec,{}).items()})
    return by_kind

def svg(path, rows_out):
    svg_root = ET.Element('svg',xmlns='http://www.w3.org/2000/svg',width='1130',height='1640',viewBox='0 0 1130 1640')
    ET.SubElement(svg_root,'rect',width='1130',height='1640',fill='#f6f8fa')
    def line(x,y,s,size=15,color='#203244'):
        ET.SubElement(svg_root,'text',x=str(x),y=str(y),fill=color,attrib={'font-family':'Malgun Gothic, Noto Sans CJK KR, sans-serif','font-size':str(size)}).text=s
    line(25,42,'DCM90s 20번 그룹 · 등록 및 설치 기록',28)
    line(25,75,'순번',16);line(90,75,'유닛',16);line(438,75,'등록 ID',16);line(900,75,'본체 / 편대·변형',16)
    for pos,rec in enumerate(rows_out):
        y=111+pos*30
        if pos%2==0: ET.SubElement(svg_root,'rect',x='15',y=str(y-21),width='1100',height='29',fill='#e8f0f4')
        line(25,y,str(rec[0]));line(90,y,rec[2]);line(438,y,rec[1],14)
        line(900,y,rec[9]+' / '+rec[10],15,'#9b431e' if '기준과 다름' in rec[9:11] else '#235c4f')
    line(25,1621,'PC 설치 보고서에 기록된 파일 대조 결과. 시나리오와 캠페인 실기는 50종 모두 확인 대기.',15)
    ET.ElementTree(svg_root).write(path,encoding='utf-8',xml_declaration=True)

def review_display_flags(out, group, catalog, blobs, registry, sources):
    changes = []
    registry_rows = {'before': [], 'after': []}
    for index in range(974,979):
        uid = group[index-951]['설치ID']
        c = catalog[uid]
        before = blobs.read(c['본체_SHA256'])
        supplied, source_path = source(sources,c['공급모드'],'aircraft/'+c['원본ID'].split(' | ')[0]+'.ini')
        key = 'hidewithactivedamagemodel'
        settings = ini(before)
        targets = {section for section, fields in settings.items() if fields.get(key)=='Flase'}
        assert targets == {'turret','gun'}
        assert 'False' in {f.get(key) for f in settings.values()}
        assert all(ini(supplied)[section][key]=='Flase' for section in targets)
        pattern = rb'(?im)^([ \t]*HideWithActiveDamageModel[ \t]*=[ \t]*)Flase(?=[ \t]*\r?$)'
        after, count = re.subn(pattern,rb'\g<1>False',before)
        assert count==2 and len(before)==len(after)
        expected = ini(before)
        for section in targets:
            expected[section][key] = 'False'
        assert ini(after)==expected and digest(before)==c['본체_SHA256']
        reg, = registry[uid]
        assert reg[-2]==digest(before)
        updated = reg.copy()
        updated[-2] = digest(after)
        for stage,data,record in [('before',before,reg),('after',after,updated)]:
            dest = out/stage/c['본체_경로']
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
            assert digest(dest.read_bytes())==record[-2]
            registry_rows[stage].append(record)
        for section in sorted(targets):
            changes.append([index,uid,c['본체_경로'],section,key,'Flase','False',source_path,digest(supplied),digest(before),digest(after)])
    for stage, records in registry_rows.items():
        (out/stage/'registry_rows.tsv').write_text(''.join('\t'.join(r)+'\n' for r in records),encoding='utf-8')
    write_csv(out/'ini_changes.csv',['순번','설치ID','경로','섹션','키','수정 전','수정 후','공급 파일','공급 SHA256','수정 전 SHA256','수정 후 SHA256'],changes)
    return len(changes)

def find_texture_sources(out, providers_dir, release, assets):
    missing = [(r[0],r[1],r[6]) for r in assets if r[2]=='부속 파일' and r[-1]=='없음']
    candidates = {}
    for index,uid,target in missing:
        record, = [a for a in release['assets'][uid] if a[0].casefold()==target.casefold()]
        dest,provider,src,size = record
        assert target==dest and target.endswith('.png')
        key = (target,provider,src,size)
        candidates.setdefault(key,[]).append(index)
    inventory = {}
    wanted = {(p,src.casefold()) for target,p,src,size in candidates}
    for archive in sorted(providers_dir.rglob('*구독자료_결과*.zip')):
        with ZipFile(archive) as z:
            for row in rows(z.read('전체파일목록.csv')):
                key = (row['Workshop ID'],row['상대 경로'].casefold())
                if key in wanted:
                    inventory.setdefault(key,[]).append(row)
    table = []
    for (dest,provider,src,size),indices in sorted(candidates.items()):
        hits = inventory[provider,src.casefold()]
        assert all(int(r['크기'])==size and r['수집 상태'].startswith('목록만') for r in hits)
        assert len({r['상대 경로'] for r in hits})==1 and hits[0]['상대 경로']==src
        table.append([dest,provider,src,size,' '.join(map(str,indices)),'공급 목록 경로·크기 일치, PNG 내용 미수록'])
    assert len({r[0] for r in table})==len(table)
    write_csv(out/'missing_textures.csv',['설치 상대경로','공급 모드','공급 상대경로','크기(바이트)','영향 순번','근거'],table)
    return len(missing),len(table)

def runtime_mentions(out,directory,group):
    # The saved logs are excerpts. Count mentions in the excerpt and keep
    # user paths, full logs, and unrelated units out of the exported table.
    archive = pack(directory,'DCM90s_Result_f8h8uael.zip')
    table = []
    for name in ('logs/LogOutput.log.json','logs/Player.log.json','logs/Player-prev.log.json','최근_전투편성.csv'):
        data=archive.read(name)
        lines=json.loads(decode(data))['excerpts'] if name.endswith('.json') else decode(data).splitlines()
        for index,row in enumerate(group,951):
            uid=row['설치ID']
            hits=[line for line in lines if re.search(re.escape(uid)+r'(?![a-z0-9_-])',line,re.I)]
            if hits:
                assert name=='logs/LogOutput.log.json' and index in (954,955)
                assert all('MISSING sensors' in line and 'SensorProfile' in line for line in hits)
                table.append([index,uid,name,len(hits),'캠페인 지도에서 센서 판독 실패 후 기본 SensorProfile 사용','게임 실행 성공 또는 개별 임무 완료 근거 없음'])
    write_csv(out/'runtime_mentions.csv',['순번','설치ID','기록','발췌 내 행수','관찰','검증 범위'],table)
    return table

def run(directory, providers_dir, out):
    out.mkdir(parents=True,exist_ok=True)
    group,cat,rel,blobs,reg,labels,origins,classes,sources,pc=load_inputs(directory,providers_dir)
    language=localization(directory)
    previous_base=nested(nested(pack(directory,'DCM90s_v4.7.0_Research.zip'),'Base_v44.zip'),'Base.zip')
    airgroups=[]
    decisions=rows(member(pack(directory,'DCM90s_OfflineRecovery_Windows.zip'),'original_decisions.csv'))
    # A single adoption decision can name several installed units, and several
    # alternative source units can also map to just one purchased unit.
    decisions_by_unit=defaultdict(list)
    for decision in decisions:
        for uid in decision['설치 키'].split(' | '):
            if uid in cat:
                decisions_by_unit[uid].append(decision)
    descriptions=dict(tsv((HERE/'descriptions.tsv').read_bytes()))
    assert set(descriptions)==set(cat)
    units,changes,files,refs,assets,equipment,pending,slots,context=[],[],[],[],[],[],[],[],[]
    snapshots = {stage:defaultdict(dict) for stage in ('before','after')}
    def issue(index,uid,kind,detail):
        pending.append([index,uid,kind,detail])
    geometry=[]
    station_checks=[]
    country_checks=[]
    for index,row in enumerate(group,951):
        uid=row['설치ID']; c=cat[uid]; provider=c['공급모드']
        registered,=reg[uid]; reg_pc,=pc['등록'][uid]; art_pc,=pc['전체유닛_재연결'][uid]
        assert reg_pc['상태']==art_pc['상태']=='등록' and reg_pc['공급 모드']==provider
        assert registered[1:3]==[row['국가'],row['종류']]==[reg_pc['국가'],reg_pc['종류']]
        is_air=c['종류']=='air'
        folder='aircraft/' if is_air else 'vessels/'
        category='aircraft_names' if is_air else 'vessel_names'
        primary, = [d for d in decisions_by_unit[uid] if int(d['순번'])==int(uid.split('_')[2])]
        raw=rel['raw'].get(uid) or primary['원본 ID']
        assert raw in c['원본ID'].split(' | ') and provider in rel['sources'][uid]
        donor=raw
        cfg,origin_cfg={},{}
        states=[]
        airgroup_keys={}
        for j,(part,suffix,m_path,m_hash) in enumerate((
            ('본체','.ini','본체 상대경로','기준 본체 SHA256'),
            ('변형·편대','_squadrons.ini' if is_air else '_variants.ini','변형·편대 상대경로','기준 변형·편대 SHA256'))):
            p,h=c[part+'_경로'],c[part+'_SHA256']
            assert (p,h)==(row[m_path],row[m_hash]) and registered[-2:][j]==rel['files'][uid][p]==h
            data=blobs.read(h); assert digest(data)==h
            donor_file=source(sources,provider,folder+donor+suffix)
            integrated_only=donor_file is None
            if integrated_only:
                assert (index,part) in {(951,'변형·편대'), (954,'본체'), (954,'변형·편대'), (955,'본체'), (955,'변형·편대')}
                assert digest(previous_base.read('payload/'+p))==h
                orig=srcpath=None
            else:
                orig,srcpath=donor_file
            hit,=[x for x in pc['공급파일'][uid] if x['경로'].casefold()==p.casefold()]
            state=hit['대조 결과'];states.append(state)
            cfg[part],origin_cfg[part]=ini(data),ini(orig) if orig is not None else {}
            if part=='본체' and not is_air:
                airgroup_keys={k.lower():k for k in ini(data,preserve_keys=True).get('airgroup',{})}
            eq=cfg[part]==origin_cfg[part]
            comparison='바이트 일치' if data==orig else '최종 INI 키·값 일치' if eq else '키·값 차이'
            if integrated_only:
                comparison='Base.zip 통합 사본 일치 · 독립 공급 파일 미확보'
                note='분리 공급 파일 없음. 통합 사본·배포 목록·레지스트리 대조'
                if part=='본체':
                    override=source(sources,provider,'overrides/'+folder+donor+suffix)
                    assert override and len(ini(override[0]))<len(ini(data)) and 'models' not in ini(override[0])
                    note+=' · 외형 전체를 포함하지 않는 공급 덮어쓰기 조각 확인'
                issue(index,uid,'공급 '+part,note)
            if state!='일치':
                old_base=digest(previous_base.read('payload/'+p))
                issue(index,uid,'설치 '+part,p+' · PC 보고서 '+state+' · Base.zip 지문 '+old_base+' · 당시 PC 지문 수치 미수록')
            files.append([index,uid,part,p,h,provider,srcpath or '',digest(orig) if orig is not None else '',comparison,state,note if integrated_only else '독립 공급 파일'])
        body=cfg['본체'];original=origin_cfg['본체']; side=cfg['변형·편대']
        label=labels[uid].copy(); old=label.copy()
        key_type='squadron' if is_air else 'variant'
        number=int(side['general']['numberof'+key_type+'s'].split('//')[0])
        slotkeys={key_type+str(i) for i in range(1,number+1)}
        pattern=re.compile(key_type+r'\d+$')
        assert {k for k in side if pattern.fullmatch(k)}=={k for k in label if pattern.fullmatch(k)}==slotkeys
        pcslots=pc['변형_미리보기'][uid]
        assert len(pcslots)==len(slotkeys) and {a['변형·편대'] for a in pcslots}==slotkeys
        # Use a supplier description only when its section exists. The fallback
        # is the archived adoption decision and the actual configuration.
        en={}
        en_id=enpath=''
        for lang in ('en','de','ru','cn'):
            entry=source(sources,provider,'language_'+lang+'/'+category+'.ini')
            if entry:
                fields=ini(entry[0]).get(raw.lower(),{})
                if fields.get('defaultdescription') and fields.get('default'):
                    en=fields
                    en_id=raw
                    enpath=entry[1]
                    break
        basis='original_decisions.csv #'+primary['순번']+' + 통합 이름·편대'
        if en:
            basis=enpath+' ['+en_id+'] + '+basis
        else:
            assert index in (952,953,954,955)
        class_before=language['unit_class_names'].get(uid,'')
        assert class_before==row['클래스 별도 표시명']
        assert not class_before or class_before==old['default']
        context.append([index,uid,raw,donor,en_id,en.get('default',''),digest(en['defaultdescription'].encode()) if en else '',primary['판정 사유'],basis])
        label['defaultdescription']=descriptions[uid]
        if not is_air:
            label['default']={
                960:'F124 작센급 (기본형)',965:'F124 작센급 (ASMD 개량형)',969:'F124 작센급 (중기개량형)',
                971:'F125 바덴뷔르템베르크급 (기본형)',973:'F125 바덴뷔르템베르크급 (중기개량형)'
            }[index]
            variants={'F219 Sachsen':'F219 작센','F220 Hamburg':'F220 함부르크','F221 Hessen':'F221 헤센',
                      'F222 Baden-Wuerttemberg':'F222 바덴뷔르템베르크','F223 Nordrhein-Westfalen':'F223 노르트라인베스트팔렌',
                      'F224 Sachsen-Anhalt':'F224 작센안할트','F225 Rheinland-Pfalz':'F225 라인란트팔츠'}
            for key in sorted(slotkeys):
                assert old[key]==en[key] and old[key] in variants
                label[key]=variants[old[key]]
            if class_before:
                snapshots['before']['unit_class_names','displayclassnames'][uid]=class_before
            snapshots['after']['unit_class_names','displayclassnames'][uid]=label['default']
            changes.append([index,uid,'unit_class_names','displayclassnames',uid,class_before,label['default'],basis])
        nation=registered[1]
        assert side['default']['nation']==nation
        for key in sorted(slotkeys):
            slot=side[key]
            first,last=map(int,slot['servicedate'].split('|'))
            assert slot['nation']==nation and int(registered[3])<=first<=last<=int(registered[4])
            country_checks.append([index,uid,nation,key,slot['nation'],first,last])
        for before_after,values in [('before',old),('after',label)]:
            snapshots[before_after][category,uid]=values
        for k,v in label.items():
            if old.get(k)!=v:
                changes.append([index,uid,category,uid,k,old.get(k,''),v,basis])
        for r in pcslots:
            k=r['변형·편대'];slots.append([index,uid,k,label[k],r['검사 결과']])
            if '확인 필요' in r['검사 결과']:issue(index,uid,'편대·변형 미리보기',k)
        if '확인 필요' in art_pc['미리보기']:issue(index,uid,'기본 미리보기','설치 이미지 또는 캐시 확인')
        for r in pc['부품재질_대조'][uid]:
            assets.append([index,uid,'재질',r['섹션'],r['키'],r['재질'],r['경로'],r['상태']])
            if r['상태']!='상대경로 후보':
                issue(index,uid,'재질 확인',r['상태']+' / '+r['재질'])
        for r in pc['텍스처_대조'][uid]:
            assets.append([index,uid,'텍스처',r['재질'],r['키'],r['참조'],r['경로'],'설치 보고서 경로'])
        for r in pc['공급파일'][uid]:
            if r['경로'] not in (row['본체 상대경로'],row['변형·편대 상대경로']):
                assets.append([index,uid,'부속 파일','','','',r['경로'],r['대조 결과']])
                if r['대조 결과']!='일치':issue(index,uid,'부속 파일',r['경로']+' · '+r['대조 결과'])
        for k,v in body.get('submodels',{}).items():
            if not re.fullmatch(r'(general_|submodel)\d+',k):
                continue
            target=v.split('//')[0].strip().lower()
            if target not in body:
                same=original.get('submodels',{}).get(k,'').casefold()==target
                geometry.append([index,uid,'Submodels.'+k,v,'명시 섹션 없음','공급 원본도 동일, 메시 직접 연결 여부 실기 대기' if same else '공급 선언과 다르거나 독립 공급 본체 없음'])
                issue(index,uid,'하위 모형',v+' · 명시 섹션 없음, 게임 메시 확인 대기')
        for sec,fields in body.items():
            n=fields.get('numberofstations','').split('//')[0].strip()
            if fields.get('type','').lower()=='hardpoint' and n.isdigit():
                absent=[str(j) for j in range(1,int(n)+1) if 'station'+str(j) not in fields]
                if absent:
                    selectable=body.get('weaponsystems',{}).get('availableloadouts','').split('//')[0]
                    presets=[name.strip().lower() for name in selectable.split(',') if name.strip()]
                    used={j for j in absent for name in presets if body.get(sec+name,{}).get('station'+j,'').strip()}
                    status='선택 구성에서 참조, 위치 처리 실기 대기' if used else '선택 구성의 해당 스테이션 직접 참조 없음'
                    station_checks.append([index,uid,sec,n,','.join(absent),','.join(sorted(used,key=int)),
                                           '독립 공급 본체 없음' if not original else '공급 원본과 동일' if fields==original.get(sec) else '공급 원본과 차이',status])
                    if used:
                        issue(index,uid,'스테이션 위치',sec+' · 선택 구성에서 쓰는 슬롯 '+','.join(sorted(used,key=int))+' · 명시 기본 위치 확인 대기')
        for r in pc['참조확인'][uid]:
            s,k=r['섹션·키'].split('.',1); val=r['값']
            assert body[s][k]==val
            tt=body[s].get('type',''); os=original.get(s,{})
            both=os.get(k)==val and os.get('type','')==tt
            if not original:
                status='통합 선언 확인, 독립 공급 본체 없음'
            elif not both:
                status='공급·통합 선언 차이'
            elif tt.casefold()=='hardpoint':
                status='공급·통합 장착점 선언'
            elif val.casefold() in body:
                status='공급·통합 선언 일치, 통합 동명 섹션 있음'
            else:
                status='공급·통합 선언 일치, 공용 정의·로딩 대기'
            external=''
            refs.append([index,uid,s,k,val,tt,status,external])
            if '대기' in status or not both:issue(index,uid,'참조',s+' / '+val+' / '+status)
        for s,fields in body.items():
            for k,v in fields.items():
                if k=='systemname' or re.fullmatch(r'ammunition\d+',k):
                    typ='systemgroups' if k=='systemname' else 'ammunition_names'
                    key=v.split('//')[0].strip(); translation=language[typ].get(key.lower(),'')
                    result='한글 포함' if re.search('[가-힣]',translation) else '대조표 영문·기호' if translation else '공유·게임 언어표 확인'
                    equipment.append([index,uid,s,k,key,typ,result])
                elif s=='airgroup':
                    target='aircraft/'+k.lower()+'.ini'
                    candidates=[source(sources,mod,path) for mod,path in sources if path==target]
                    paths=[name+' @ '+digest(data) for data,name in candidates]
                    status='단일 공급 모드 후보' if len(paths)==1 else '복수 공급 모드 후보' if paths else '게임 기본·공유 기체 확인 대기'
                    airgroups.append([index,uid,airgroup_keys[k],v,original.get(s,{}).get(k,''),status,' | '.join(sorted(paths))])
                elif 'sound' in k or 'audioclip' in k or ('rotor' in s and k in ('mesh','material')) or k in ('resourcesfolder','resourcesroot','resourcesmesh'):
                    assets.append([index,uid,'모델·음향·항공 설정',s,k,v,'','통합 INI 선언'])
        units.append([index,uid,label['default'],c['종류'],registered[1],registered[3],registered[4],provider,donor,*states,
                      art_pc['미리보기'],number,sum('확인 필요' not in x['검사 결과'] for x in pcslots),len(pc['참조확인'][uid]),'미검증','미검증'])
    write_csv(out/'country_checks.csv',['순번','설치ID','등록 국가','편대·변형','편대 국가','시작(게임)','종료(게임)'],country_checks)
    write_csv(out/'units.csv',['순번','설치ID','표시명','종류','국가','시작연도(게임)','종료연도(게임)','공급모드','대조 원본ID','본체 설치','편대·변형 설치','기본 미리보기','편대·변형 수','미리보기 판독','참조 경고','시나리오','캠페인'],units)
    write_csv(out/'file_evidence.csv',['순번','설치ID','구분','통합 상대경로','통합 SHA256','공급 모드','공급 ZIP!경로','공급 SHA256','원본·통합 비교','PC 보고서','비고'],files)
    write_csv(out/'translation_changes.csv',['순번','설치ID','언어표','섹션','키','수정 전','수정 후','근거'],changes)
    write_csv(out/'description_sources.csv',['순번','설치ID','채택 원본ID','비교 모델ID','공급 언어표 섹션','공급 이름','공급 설명 UTF8 SHA256','기존 채택 메모','출처'],context)
    write_csv(out/'model_checks.csv',['순번','설치ID','섹션 또는 키','참조','판정','비고'],geometry)
    write_csv(out/'station_checks.csv',['순번','설치ID','섹션','선언수','명시 위치 없는 슬롯','선택 구성 직접 참조 슬롯','대조','판정'],station_checks)
    write_csv(out/'references.csv',['순번','설치ID','섹션','키','값','통합 유형','정적 판정','공급 공용 정의'],refs)
    write_csv(out/'airgroups.csv',['순번','함정 ID','탑재 기체 ID','통합 편성','공급 편성','정적 결과','확인 경로'],airgroups)
    write_csv(out/'variants.csv',['순번','설치ID','키','표시명','설치 미리보기'],slots)
    write_csv(out/'equipment.csv',['순번','설치ID','섹션','키','게임 ID','언어표','대조 결과'],equipment)
    write_csv(out/'assets.csv',['순번','설치ID','종류','설정','키','참조','경로','결과'],assets)
    for stage, tables in snapshots.items():
        folder=out/stage/'language_ko'
        folder.mkdir(parents=True,exist_ok=True)
        for kind in sorted({k for k,s in tables}):
            chunks=[]
            for (table,section),fs in tables.items():
                if kind==table:
                    chunks.extend(['['+section+']',*[k+'='+v for k,v in fs.items()],''])
            data='\n'.join(chunks)+'\n'
            (folder/(kind+'.ini')).write_text(data,encoding='utf-8-sig')
            for (table,section),fs in tables.items():
                if table==kind:assert ini(data.encode())[section]==fs
    for index,uid,table,section,key,old,new,basis in changes:
        before=snapshots['before'].get((table,section),{}).get(key,'')
        assert old==before and snapshots['after'][table,section][key]==new
    # Reapply only the reviewed keys and compare the entire resulting namespace.
    merged={t:dict(v) for t,v in snapshots['before'].items()}
    for repeat in range(2):
        count=0
        for index,uid,table,section,key,old,new,basis in changes:
            fields=merged.setdefault((table,section),{})
            if fields.get(key,'')!=new:
                assert fields.get(key,'')==old
                fields[key]=new
                count+=1
        assert count==(len(changes) if repeat==0 else 0)
    assert merged==snapshots['after']
    missing_rows,missing_textures=find_texture_sources(out,providers_dir,rel,assets)
    log_mentions=runtime_mentions(out,directory,group)
    for index,uid,name,count,detail,_ in log_mentions:
        issue(index,uid,'PC 로그',detail)
    write_csv(out/'open_items.csv',['순번','설치ID','구분','확인 사항'],pending)
    model_changes=review_display_flags(out,group,cat,blobs,reg,sources)
    svg(out/'units.svg',units)
    assert [r[0] for r in units]==list(range(951,1001)) and len(files)==100
    assert len({tuple(r[2:5]) for r in changes})==len(changes)
    summary={'units':len(units),'kinds':dict(Counter(r[3] for r in units)),'installed':dict(Counter(r[9] for r in files)),
             'changes':len(changes),'changed_units':len({r[1] for r in changes}),'basic_preview':sum('확인 필요' not in r[11] for r in units),
             'variants':len(slots),'variant_preview':sum('확인 필요' not in r[-1] for r in slots),'refs':dict(Counter(r[-2] for r in refs)),
             'airgroups':dict(Counter(r[-2] for r in airgroups)), 'missing_texture_rows':missing_rows,'distinct_missing_textures':missing_textures,'runtime_mentioned_units':len(log_mentions),
             'asset_checks':dict(Counter(r[2] for r in assets)),'equipment_labels':dict(Counter(r[-1] for r in equipment)),
             'source_file_comparisons':sum(bool(r[7]) for r in files),'model_changes':model_changes,'scenario_confirmed':0,'campaign_confirmed':0,'next':BOUNDARIES[-1]}
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--providers',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(run(args.inputs,args.providers,args.out),ensure_ascii=False,indent=2))
