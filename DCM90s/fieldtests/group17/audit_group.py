"""Read the Group 17 handoff. Write review records only."""
import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

parser = argparse.ArgumentParser()
parser.add_argument('--inputs', type=Path, default=Path(__file__).resolve().parent.parent/'mid16/followup')
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
out = args.out
out.mkdir(exist_ok=True, parents=True)
sha = lambda data: hashlib.sha256(data).hexdigest()
def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def table(name, header, records):
    with (out/name).open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(records)
def parse(data):
    result = {}
    section = ''
    for line in data.decode('utf-8-sig').splitlines():
        line = line.strip()
        if line.startswith('[') and ']' in line:
            section = line[1:line.index(']')].lower()
            result.setdefault(section, {})
        elif section and '=' in line and not line.startswith(('#',';','//')):
            key, value = line.split('=',1)
            result[section][key.strip().lower()] = value.strip()
    return result

inputs = args.inputs
archive = inputs/'group17_inputs.zip'
queue = inputs/'group17_queue.csv'
language = inputs/'group17_language_registry.json'
assert [sha(f.read_bytes()) for f in [archive,queue,language]] == [
    '690667b1e512776f5f4b2082cd2da0ebc651264d8648c92508cc1ec63cf03aca',
    '449b3eb2de1ddc5720a190b1a0f8d0061154c57fa88510e751b76d4b738fe351',
    'ead41b52c481b90fa69729fdc777f7b027234a339e57fdeb51a2d7d2b7fe99ca']
z = zipfile.ZipFile(archive)
assert z.testzip() is None and queue.read_bytes() == z.read('group17_queue.csv')
q = rows(queue.read_bytes())
registry = json.loads(language.read_bytes())
ids = [r['설치ID'] for r in q]
assert [int(r['순번']) for r in q] == list(range(801,851))
assert len(set(ids)) == 50 and set(ids) == set(registry)
assert ids[0]=='d9_review_1914_uae_m2k_ead' and ids[-1]=='d9_review_1955_usaf_f-16_block70_turkey'
reports = {Path(n).stem: rows(z.read(n)) for n in z.namelist() if n.startswith('검사후/')}
for report in reports.values():
    assert {r['등록 ID'] for r in report} <= set(ids)
desc = {
'uae_m2k_ead':'아랍에미리트용으로 제작한 미라주 2000의 초기형이다.',
'uae_m2k_rad':'아랍에미리트용 미라주 2000 정찰형이다.',
'uk_a330_mrtt':'에어버스 A330 여객기를 바탕으로 개발한 광동체 공중급유·수송기다.',
'uk_a400m_airdroop-para':'유럽에서 개발한 4발 터보프롭 군용 수송기다.',
'ukr_m2k-5f':'다쏘가 미라주 III의 후속기로 개발한 미라주 2000 계열의 다목적 전투기다.',
'usa_ah-64a':'승무원 두 명이 앞뒤로 앉는 쌍발 공격헬기다. 기수에 야간 관측용 센서를 갖췄다.',
'usa_ah-64d':'아파치 롱보 형식으로 전자식 조종석과 개량된 센서를 갖췄다.',
'usa_ah-64e':'AH-64D를 바탕으로 정보 공유 기능을 발전시킨 아파치 가디언 형식이다.',
'usaf_a-7d':'A-4를 대체하기 위해 개발한 A-7 계열의 미 공군형이다.',
'usaf_b-1b_dts':'로크웰이 개발한 가변익 초음속 중폭격기로 1985년에 취역했다.',
'usaf_b-2_spirit':'노스럽이 개발한 전익형 아음속 전략폭격기다. 승무원 두 명이 탑승한다.',
'fra_cv_clemenceau_60_low':'프랑스 해군이 전후 설계한 항공모함으로 클레망소와 포슈 두 척이 건조됐다.',
'usaf_e-3a_bl15':'보잉 707 여객기를 기반으로 개발한 미 공군 공중조기경보통제기다.',
'usaf_ef-111':'F-111A를 기반으로 제너럴 다이내믹스와 그러먼이 개발한 전자전기다.',
'usaf_f-111f':'미 전술공군용 F-111의 최종 생산형으로 항공전자 장비와 엔진이 변경됐다.',
'usaf_f-117':'미 공군이 운용한 단좌 쌍발 아음속 스텔스 공격기다.',
'usaf_f-15e':'F-15를 바탕으로 지상 공격과 공중전 임무를 수행하도록 개발한 복좌기다.',
'usaf_f-15e_SE':'공대지·공대공 임무를 겸하는 F-15E 계열로 기체 옆면에 밀착형 연료 탱크를 장착한다.',
'usaf_f-15ex_SEII':'보잉이 F-15QA를 바탕으로 개발한 다목적 전투기다.',
'usaf_f-16_block70':'록히드 마틴이 수출용으로 생산한 F-16 블록 70 형식이다.'}
for key in ('usa_a-10a','usa_a-10c'):
    desc[key]='미국에서 지상군 근접항공지원을 위해 개발한 단좌 쌍발 공격기다.'
for key in ('usaf_ac-130a','usaf_ac-130a_83','usaf_ac-130h','usaf_ac-130j'):
    desc[key]='미국의 C-130 수송기를 바탕으로 개발한 지상 지원용 건십이다.'
nick = dict(zip('Ghost Rider|Azrael|Night Stalker|Jaws of Death|Ultimate End|Spirit 03|Nightstalker|Excalibur|The Hussy|Grave Digger|Heavy Metal|Iron Maiden|Wicked Wanda|Preditor|Death Angel'.split('|'),
'고스트 라이더|아즈라엘|나이트 스토커|조스 오브 데스|얼티밋 엔드|스피릿 03|나이트스토커|엑스칼리버|더 허시|그레이브 디거|헤비 메탈|아이언 메이든|위키드 완다|프레디터|데스 엔젤'.split('|')))
units, changes, refs, pending, assets, systems, langrows = [], [], [], [], [], [], []
svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg',width='1100',height='1560',style='background:white;color:black')
snap = {'before':{},'after':{}}
for r in q:
    uid, ordinal, original = r['설치ID'], int(r['순번']), r['원본ID']
    def report(name):
        return [x for x in reports[name] if x['등록 ID']==uid]
    reg, = report('등록')
    pc, = report('전체유닛_재연결')
    record = registry[uid]
    roster = record['registry'][1]
    assert record['ordinal']==ordinal and roster[0]==uid and reg['상태']==pc['상태']=='등록'
    assert reg['공급 모드']==r['공급 모드'] and reg['종류']==r['종류']
    blobs = {}
    for part in ('본체','변형·편대','공급 본체','공급 변형·편대'):
        digest = r[part+' SHA256']
        data = z.read('sha256/'+digest)
        assert sha(data)==digest
        blobs[part]=parse(data)
    assert roster[-2:]==[r[k+' SHA256'] for k in ('본체','변형·편대')]
    for part in ('본체','변형·편대'):
        path=r[part+' 경로']
        hits=[x for x in report('공급파일') if x['경로'].casefold()==path.casefold()]
        assert len(hits)==1 and hits[0]['대조 결과']=='일치'
    labels={k:v[0] for k,v in record['language_ko'].items()}
    before=labels.copy()
    sec=blobs['변형·편대']
    variants={k for k in sec if re.fullmatch(r'(squadron|variant)\d+',k)}
    assert variants=={k for k in labels if re.fullmatch(r'(squadron|variant)\d+',k)}
    names=[n for n in z.namelist() if n.startswith('configs/') and '/'+r['공급 모드']+'/' in n and '/language_en/' in n]
    name,=names
    en=parse(z.read(name))[original.lower()]
    if en.get('defaultdescription'):
        labels['defaultdescription']={k.lower(): v for k,v in desc.items()}[original.lower()]
    else:
        pending.append([uid,'설명','공급 원문 공란'])
    for k in sorted(variants):
        old=labels[k]
        for term,ko in nick.items():
            if (old==term or old.endswith(' '+term)) and term.lower() in en.get(k,'').lower():
                labels[k]=old.removesuffix(term)+ko
        if old==en.get(k)=='Foch R99,Foch':
            labels[k]='포슈 R99,포슈'
    for k,v in labels.items():
        langrows.append([uid,k,v,record['language_ko'].get(k,['',''])[1],en.get(k,'')])
        if before.get(k)!=v:
            changes.append([uid,k,before.get(k,''),v,name,original,en.get(k,'')])
    snap['before'][uid]=before
    snap['after'][uid]=labels
    variants_pc=report('변형_미리보기')
    assert {x['변형·편대'] for x in variants_pc}==variants
    for x in variants_pc:
        if '확인 필요' in x['검사 결과']: pending.append([uid,x['변형·편대'],x['검사 결과']])
    if '확인 필요' in pc['미리보기']: pending.append([uid,'기본 미리보기',pc['미리보기']])
    if ordinal==833:
        old=b'HideWeaponsInsideSystem=Flase'
        new=b'HideWeaponsInsideSystem=False'
        data=z.read('sha256/'+r['본체 SHA256'])
        supplier=z.read('sha256/'+r['공급 본체 SHA256'])
        assert old in supplier.splitlines() and data.splitlines().count(old)==1
        assert b'=False' in data and any(b'HideWeaponsInsideSystem=True' in z.read('sha256/'+a['본체 SHA256']).splitlines() for a in q)
        fixed=data.replace(old,new)
        assert parse(fixed)['weaponsystem1']['hideweaponsinsidesystem']=='False'
        assert fixed.replace(new,old,1)==data
        location=out/'review'/r['본체 경로']
        location.parent.mkdir(parents=True,exist_ok=True)
        location.write_bytes(fixed)
        table('ini_changes.csv',['설치ID','경로','섹션','수정 전','수정 후','공급 원본 SHA256','수정 전 SHA256','수정 후 SHA256'],[[uid,r['본체 경로'],'WeaponSystem1',old.decode(),new.decode(),r['공급 본체 SHA256'],sha(data),sha(fixed)]])
    for x in report('참조확인'):
        v=x['값'].lower()
        section,key=x['섹션·키'].split('.',1)
        config=blobs['본체'][section]
        origin=blobs['공급 본체'].get(section,{})
        assert config[key].lower()==v
        status='공유·게임 정의 미확인'
        if config.get('type','').lower()=='hardpoint' and config.get('station1') and origin.get('systemname')==config[key]:
            status='본체·원본 장착점 선언'
        elif config.get('type')=='Hardpoint' and config.get('numberofstations')==origin.get('numberofstations')=='0':
            status='본체·원본 장착점 0개 선언'
        elif config.get('type')=='Chaff' and config.get('associatedmagazine','').lower() in blobs['본체']:
            status='본체 탄약고 연결·공유 정의 미확인'
        refs.append([uid,x['섹션·키'],x['값'],status,origin.get(key,'')])
        if '미확인' in status: pending.append([uid,x['섹션·키'],x['값']+' / '+status])
    for part in ('본체','변형·편대'):
        for section,kv in blobs[part].items():
            for k,v in kv.items():
                if re.search('model|icon|material|texture|sound|inherit|mesh|bundle|resource|livery',k) and v:
                    assets.append([uid,part,section,k,v,blobs['공급 '+part].get(section,{}).get(k,'')])
                if k in ('systemname','ammunition','ammunitionname','mount','weaponname','sensorname'):
                    systems.append([uid,section,k,v,blobs['공급 '+part].get(section,{}).get(k,''),'장비 언어표·화면 미확인'])
    for x in report('부품재질_대조'):
        if x['상태']=='복수 후보': pending.append([uid,x['설정']+' / '+x['섹션'],x['재질']+' / 복수 후보'])
    for x in report('공급파일'):
        if x['대조 결과']=='크기 일치': pending.append([uid,'설치 지문 없음',x['경로']+' / 크기만 일치'])
    pending.append([uid,'게임 확인','장비 표시명·모델·텍스처·아이콘 실표시 및 시나리오·캠페인 로그 미수록'])
    counts=sum(1 for x in changes if x[0]==uid)
    units.append([*r.values(),roster[3],roster[4],len(variants),pc['미리보기'],sum(x['검사 결과'].startswith('디코딩') for x in variants_pc),counts,'일치','일치','미확인','미확인'])
    ET.SubElement(svg,'text',x='16',y=str(30+(ordinal-801)*31),fill='#16283b',style='font:16px sans-serif').text=f"{ordinal}   {record['class_name']}   ·   {uid}"
for report_name,records in reports.items():
    table(report_name+'.csv', list(records[0]), [row.values() for row in records])
table('units.csv',[*q[0],'시작년도','종료년도','변형 수','기본 미리보기','변형 판독 수','수정 키','본체 설치','편대 설치','시나리오','캠페인'],units)
table('translation_changes.csv',['설치ID','키','수정 전','수정 후','공급 언어표','원본 섹션','공급 원문'],changes)
table('language.csv',['설치ID','키','작업본','기존 출처','공급 키 원문(분리 편대 순번은 다를 수 있음)'],langrows)
table('references.csv',['설치ID','섹션·키','값','정적 대조','공급 동일 섹션 값'],refs)
table('open_items.csv',['설치ID','항목','미확인 근거'],pending)
table('equipment.csv',['설치ID','섹션','키','통합 값','공급 동일 섹션 값','한글'],systems)
table('assets.csv',['설치ID','파일 구분','섹션','키','통합 값','공급 동일 섹션 값'],assets)
ET.ElementTree(svg).write(out/'units.svg',encoding='utf-8',xml_declaration=True)
for state,items in snap.items():
    with (out/(state+'.ini')).open('w',encoding='utf-8',newline='\n') as f:
        for uid,labels in items.items():
            f.write('['+uid+']\n')
            for k,v in labels.items(): f.write(f'{k}={v}\n')
    assert parse((out/(state+'.ini')).read_bytes())=={k.lower():v for k,v in items.items()}
assert len({(x[0],x[1]) for x in changes})==len(changes)
print(len(changes),len(set(x[0] for x in changes)),Counter(x[3] for x in refs))
