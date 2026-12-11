"""Reconcile all 212 group decisions against each mod roster ID, separately by start year."""
from pathlib import Path
from collections import Counter, defaultdict
import csv
import sys

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def build(intake,registry,previous,out):
    proposals=read(next(intake.glob('03*/ship_counts.csv')))
    done={(r['국가'],r['함급']):r['사유'] for r in read(previous) if r['판정']=='적용'}
    members=defaultdict(list)
    for r in read(next(intake.glob('02*/balance_draft.csv'))):
        if r['kind'] in ('ship','sub'):
            members[r['nation'],r['class_name']].append(r)
    with registry.open(encoding='utf-8-sig') as f:
        data={(r[1],r[0]):int(r[5]) for r in csv.reader(f,delimiter='\t') if len(r)>=10}
    specifics={
        ('NewZealand','Rothesay급(뉴질랜드)'):'뉴질랜드 제안 9의 근거란은 영국 발주 계획을 인용한다. RNZN 발주 2척과 등록 상한 2가 일치. 9로 상향할 근거 없음.',
        ('Algeria','Nanuchka급(Project 1234)'):'3척 도입·1척 취소라는 초안 주석. 4번째가 알제리의 계획분인지 계약 출처 대조.',
        ('Greece','Elli급(ex-Kortenaer, 그리스)'):'초안이 네덜란드 건조분과 그리스 보유·계획을 혼용. 그리스에 귀속된 수량과 연도 대조.',
        ('Greece','Tiger급(Type 148)'):'서독에서 이전된 선체의 국가별 취역 연도와 그리스 유사형 식별 필요.',
        ('Italy','Sauro급'):'Longobardo 배치가 다른 ID로 등록. 전체급 8을 한 ID에 할당할 경우의 중복 점검.',
        ('Japan','Asashio급(1966)'):'대상 ID가 개별함 Arashio. 함급 전체 척수를 단일 명명함에 적용해도 되는지 확인.',
        ('Japan','Takatsuki급'):'원본 1985년 jmsdf_dd_takatsuki_84와 확장 ID가 동시에 존재. 기본·확장 함번 중복 점검.',
        ('UK','Type 43'):'초안은 1985년 8척과 별도로 주석에서 밸런스 2척을 제안. 실제·계획·게임 값 구분 필요.',
        ('UK','Type 82(Bristol급)'):'실제 1척과 취소 계획분을 구분. 1985년에 계획분까지 열지 결정할 대상.',
    }
    counts=Counter()
    seen=set()
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['국가','함급','HF1 상태','유닛 ID 수','등록 ID별 현재 상한','1972 제안','1985 제안','1972 비교','1985 비교','실제/계획 초안','검토 의견','초안 출처'])
        for g in proposals:
            key=g['nation'],g['class_name']
            rows=members[key]
            assert key not in seen and len(rows)==int(g['n_units'])
            seen.add(key)
            cur=[data[g['nation'],r['unit_id']] for r in rows]
            assert cur==[int(r['cur_cap']) for r in rows]
            years=[int(g['prop_cap_'+str(y)]) for y in (1972,1985)]
            def compare(y):
                if y==0:return '연도 제안 0 · 실시간 발주 판정 별도'
                return '등록 상한 일치' if all(n==y for n in cur) else '등록 상한과 차이'
            if key in done:
                status='기존 반영';note=done[key]
            elif not (g['real_built'] or g['planned']):
                status='식별·척수 근거 부족';note='함급 식별 또는 해당 국가의 생산·도입/계획 근거를 먼저 확인.'
            elif not any(years):
                status='두 캠페인 제안 0';note='연도표를 런타임 강제 0으로 적용하면 조기 연구·IF 획득 권리와 충돌할 수 있음.'
            elif len(rows)>1:
                status='복수 ID · 공동 한도 검토';note='기본형·개장형별 동일 함번, 공용 한도와 원본 게임 ID를 대조. ID별 수량 단순 합산 금지.'
            elif any(y>0 and cur[0]!=y for y in years):
                status='단일 ID · 양수 상한 차이';note=specifics[key]
            else:
                status='단일 ID · 양수 상한 일치';note='양수 제안이 있는 연도에서 숫자가 일치. 실제 UI 발주 가능 여부는 별도.'
            counts[status]+=1
            w.writerow([*key,status,len(rows),' | '.join(r['unit_id']+'='+str(v) for r,v in zip(rows,cur)),*years,*map(compare,years),'/'.join([g['real_built'] or '?',g['planned'] or '?']),note,g['source']])
    assert len(seen)==len(members)==212 and sum(map(len,members.values()))==539
    return counts
if __name__=='__main__':
    print(build(*(Path(p) for p in sys.argv[1:])))
