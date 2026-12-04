"""Develop release rules from the local v4.8.0 roster and workshop audit inputs."""
import csv
import json
from collections import defaultdict,Counter
from pathlib import Path
from audit import W,m,sha,native,read,fields,decode,INPUT,ROOT
import sys
sys.path.insert(0,str(ROOT/'pack/tools'))
import repair
from locale_ini import patch
from baseline import tuned

out=ROOT/'pack'
inventory=json.loads((INPUT/'missile481_inventory.json').read_text())
casi='https://www.airuniversity.af.edu/Portals/10/CASI/documents/Research/Infrastructure/2020-11-%2030%20Air-to-Air%20Missiles%20and%20Guidance%20Systems.pdf#page=41'
mcia='https://info.publicintelligence.net/MCIA-ChinaHandbookAppendices.pdf#page=145'
roe='https://research-solution.com/uplode/book/book-52479.pdf#page=123'
pub='공개 제원집'
cat='수출 카탈로그'
bal='게임 밸런스'
spec={'builds':sorted(set(json.load((INPUT/'builds.json').open()).values())),'rounds':{},'units':{}}
reports=[]; table=[]; verified={}
maps=defaultdict(dict)
def where(it):
 h=it['hash']
 if h in m.source.NameToInfo:return m.source.read(h)
 for p in native['ammunition/'+it['id']+'.ini'].values():
  if sha(read(p))==h:return read(p)
 return next(m.base.read(n) for n in it['origins'] if n in m.base.NameToInfo)
def observation(n):
 if n=='plaaf_kh-29te':return '수출 카탈로그 사거리와 반올림 범위에서 일치. 중량은 참고치 이하.','https://roe.ru/pdfs/pdf_4715.pdf'
 if n in ('su_kh31p','su_as-17a'):return 'Kh-31P 기본형. 수출 카탈로그 상한과 반올림 범위에서 일치.',roe
 if n=='plaaf_pl-8b':return 'PL-8B 개량형. 기본형 표의 상한은 전용하지 않음.',casi
 if 'pl-10' in n or 'pl10' in n:return '국내용·탑재 팩별 중량 차이. 본문에서 명시한 수출형 PL-10E와 동일 중량인지 확인 보류.',casi
 if 'pl-15' in n or 'pl15' in n:return '국내용 PL-15. 수출형 PL-15E 수치를 전용하지 않음.',casi
 if 'ls-6' in n or '_ls6' in n or 'tl-20' in n:return '유도폭탄 계열. 엔진의 Missile 분류를 사용.',''
 if 'wz-8' in n:return '무인정찰기. 엔진의 Missile 분류를 사용.',''
 return '탑재 정의 식별. 이 판에서 동형·동조건 공개 상한 미확정.',''
for it in inventory['items'].values():
 n=it['label'][0];mid=it['id']
 data=where(it);f=fields(data)
 edits=[]; reasons=[]
 def change(sec,key,old,new,criterion,why,src=''):
  if f.get((sec.lower(),key.lower()))!=old:raise ValueError((n,key,old,f.get((sec.lower(),key.lower()))))
  edits.append([sec,key,old,new]); reasons.append((criterion,why,src))
 name=''; ko=''; en=''
 if n=='ls_pl4':
  name='PL-4';ko='공대공 미사일';en='AAM'
  change('Guidance','MaxLaunchRange','28.8','9.7',pub,'CASI 기본형 18 km. 모드 원본 주석에 AIM-7D 수치 차용 명시. 게임 단위 해리로 내림.',casi)
 elif n=='plaaf_pl-8':
  name='PL-8';ko='공대공 미사일';en='AAM'
  change('Guidance','MaxLaunchRange','10.8','8.09',pub,'CASI 기본형 15 km를 게임 해리 단위로 내림. PL-8B는 별도 검수.',casi)
 elif n in ('su_kh31a','su_as-17'):
  name='Kh-31A';ko='공대함 미사일';en='ASM'
  assert '# KH-31A' in decode(data).upper()
  change('Guidance','MaxLaunchRange','37.83','26.99',cat,'기본형으로 명시된 파일에 Rosoboronexport 수출판 공시 최대 50 km 적용. 자료별 차이가 있어 이 판은 수출 카탈로그 기준.',roe)
 elif n=='plaaf_pl-12' and it['mass']=='205':
  name='PL-12';ko='공대공 미사일';en='AAM'
  change('General','Mass','205','199',pub,'CASI PL-12/SD-10 표와 다른 두 PL-12 게임 정의의 199 kg 일치. PL-12A 별도.',casi)
 elif n in ('plan_yj-83','plaaf_yj-83'):
  ship=n.startswith('plan_')
  assert all(W[k]['kind']==('ship' if ship else 'air') for k in it['uses'])
  name='YJ-83';ko='함대함 미사일' if ship else '공대함 미사일';en='SSM' if ship else 'ASM'
  change('General','Mass',('850' if ship else '715'),('715' if ship else '555'),pub,'MCIA YJ-83 표의 발사중량. 장착 유닛으로 함상형과 항공형 구분. 파생형 표기는 별도.',mcia)
  if not ship:change('WarheadData','Power','220','39',bal,'JH-7A판. YJ-83 계열의 다른 모드 정의에서 공통으로 쓰이는 피해 39에 정렬.')
 elif n=='plaaf_kd-88' and it['power']=='220':
  name='KD-88';ko='공대지 미사일';en='ASM'
  change('WarheadData','Power','220','39',bal,'같은 기본 KD-88의 다른 팩과 피해값 일치. 39인 기존 정의도 확인.')
 elif n=='plan_yj-20':
  name='YJ-20';ko='함대함 미사일';en='SSM'
  change('WarheadData','Power','110','80',bal,'다른 중국 055형 추가팩의 같은 YJ-20 게임 피해값에 정렬.')
  change('Guidance','MaxLaunchRange','995','700',bal,'다른 055형 추가팩의 YJ-20 게임 상한에 정렬. 실물 사거리 추정값이 아님.')
 if edits:
  key='d9m481_'+sha((mid+':'+it['hash']).encode())[:14]
  end,conf,num=patch(data,[(s,k,{v},w) for s,k,v,w in edits])
  assert not conf and num==len(edits)
  providers=[k for k,p in native['ammunition/'+mid+'.ini'].items() if sha(read(p))==it['hash']]
  spec['rounds'][key]={'original':mid,'name':name,'before':it['hash'],'after':sha(end),'providers':providers,'edits':edits,'ko':','.join([name,name,ko,ko]),'en':','.join([name,name,en,name])}
  verified[key]=data
  for u in it['uses']:maps[u][mid]=key
  for e,(kind,note,url) in zip(edits,reasons):
   reports.append([name,mid,kind,e[1],e[2],e[3],('해리' if e[1]=='MaxLaunchRange' else 'kg' if e[1]=='Mass' else '게임 피해값'),len(it['uses']),note,url])
 note,url=observation(n)
 table.append([n,mid,it['hash'][:12],len(it['uses']),';'.join(sorted(it['uses'])),('조정' if edits else '유지·보류'),('변경 내역 참조' if edits else note),url])
for uid,mapping in maps.items():
 w=W[uid];b=tuned(m.ini(uid),w['edits'])
 assert sha(b)==w['after']
 new=repair.rebound(b,mapping)
 spec['units'][uid]={'path':('aircraft/' if w['kind']=='air' else 'vessels/')+uid+'.ini','map':mapping,'before':sha(b),'after':sha(new)}
(out/'tools/rules.json').write_text(json.dumps(spec,sort_keys=True,indent=1,ensure_ascii=False),encoding='utf8')
def write(name,header,rows):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as stream:
  wr=csv.writer(stream);wr.writerow(header);wr.writerows(sorted(rows))
write('01_변경내역.csv',['탄종','원본 게임 ID','근거 구분','필드','기존','조정','단위','참조 유닛 ID 수','판정 근거','공개 출처'],reports)
write('02_탄종대조.csv',['공급자 원본 표기','게임 참조 ID','정의 식별값','유닛 ID 수','참조한 중국 유닛 ID','판정','비고','참고자료'],table)
write('03_중국유닛별.csv',['중국 유닛 ID','원본 유닛','분류','연결된 엔진 Missile형 ID 수','확인된 탑재 ID','미확인 탑재·탄약 참조 (다른 장착물 포함)','미해결 별칭 경로','변경 대상 탄종 ID 수'],[[u,d['raw'],d['kind'],len(d['missiles']),';'.join(d['missiles']),';'.join(d['unresolved']),d['alias_unresolved'],len(maps.get(u,{}))] for u,d in inventory['units'].items()])
print('Units scanned',len(W),'engine types',len(table),'types with changes',len(verified),'unit ids',len(maps),'field edits',len(reports),'identified missile definitions by national platform',sum(bool(v['missiles']) for v in inventory['units'].values()),'unique labels with game missile type:',len(set(t[0] for t in table)), 'unresolved alias',sum(bool(v['alias_unresolved']) for v in inventory['units'].values()))
