import csv
import json
from collections import Counter
from pathlib import Path
from select_pools import choose,loadcsv
def render(intake,root,release):
    review=release/'Review'
    filtered={'ship':{1:'게임 내 동형 탄약의 160 nm 값으로 통일.',2:'이미 비교 기준 160 nm.',4:'18C는 지상공격 구성에도 연결된다. 일반 대함형의 수치를 적용할 근거 확인 필요.',7:'기존 290 nm 대함형 정의에 맞춤. 18C와 수출 E형 제외.',14:'두 센서 정의의 역할·채널이 달라 같은 이름만으로 일괄 통합할 수 없다.',16:'표적 지령용 공유 장치의 게임 동작 확인 필요.',18:'055 실함 계열 30 kn. 후기 IF 및 2026 변형 제외.',19:'052D 계열 30 kn.',20:'052C 계열 30 kn.',21:'054A 중국 계열 27 kn. 파키스탄형 제외.',25:'052B 계열 29 kn.',30:'2017형 WeaponSystem14~17은 각 8셀. WeaponSystem2~5의 경사형 발사관 16기를 VLS에 더하면 과다 집계된다.',31:'가상 설계로 실함 카탈로그 대응 없음.'},
              'air':{4:'J-16 표준형 2개 파일의 고고도 제한과 AB 속도 성분을 함께 2.0으로 설정. J-16D 제외.',7:'J-20A 고고도 제한과 AB 속도 성분을 2.0으로 설정. DIA의 Mach 2 class를 게임에 표현한 값.',22:'H-6N WZ-8_Datalink는 Type=Targeting, Mode=RadioCommand. 수색 레이더 KLC-6A는 별도 슬롯.',25:'전자감시기 탐지 수치의 기준 표적·측정 조건 확인 필요.',26:'KJ-600 전용 공개 수치와 표적 조건 확인 필요.'}}
    changed={'ship':{1,7,18,19,20,21,25},'air':{4,7}}
    for kind,filename in [('ship','china_overbalance.csv'),('air','china_overbalance_air.csv')]:
        rows=loadcsv(next(intake.glob('04*/'+filename)))
        with (review/('중국_함선.csv' if kind=='ship' else '중국_항공.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['제보행','대상','항목','뮤즈 비교표의 기존값','판정','사유'])
            for i,r in enumerate(rows,1):
                status='적용' if i in changed[kind] else '현행 유지' if r['등급']=='정상' or i in ({2,30} if kind=='ship' else {22}) else '확인 필요'
                detail=filtered[kind].get(i,'제안서에서 정상 범위로 분류. 이번 적용 대상에서 제외.' if status=='현행 유지' else '제시된 자료만으로 이 변형에 적용할 조건과 교체값을 확정할 수 없음. '+r['수정 제안'])
                w.writerow([i,next(iter(r.values())),r['항목'],r['게임 값'],status,detail])
    pools={ (group['nation'],group['class_name']) for group,_ in choose(intake,root)}
    with (review/'함급_212그룹.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['국가','함급','대상 ID 수','제안 1972','제안 1985','판정','사유'])
        for r in loadcsv(next(intake.glob('03*/ship_counts.csv'))):
            key=r['nation'],r['class_name']; why='연도별 0은 연구 완료 발주와 충돌 가능. 양수도 국가 보유·동일 선체 범위가 확정된 항목부터 반영.'
            status='유보'
            if key in pools:status='적용';why='같은 국가·함번 텍스처 집합이 두 변형에서 일치. 유효 연도 양수 상한을 두 ID에서 공유.'
            elif key[0]=='Germany' and 'Tiger' in key[1]:status='적용';why='기존 단일 ID 한도 1을 12로. 연구·연도 게이트는 별개.'
            elif key[0]=='Argentina' and 'Almirante Brown' in key[1]:status='적용';why='1985년 기존 6을 4로. 해당 해군 공식 자료 4척 확인.'
            elif not r['real_built'] and not r['planned']:why='확인 필요. 건조·계획 척수 또는 함급 식별 근거 부족.'
            elif key[0]=='Japan' and 'Takatsuki' in key[1]:why='원본 1985년 캠페인에도 jmsdf_dd_takatsuki_84가 등장. 단독 상향 시 중복 가능.'
            elif key[0]=='Italy' and 'Sauro' in key[1]:why='Longobardo 배치와 전체급 사이 중복 가능.'
            elif key[0]=='Greece' and 'Tiger' in key[1]:why='서독에서 이전된 선체와 그리스의 유사 형식 분리 및 이전 연도 확인 필요.'
            w.writerow([*key,r['n_units'],r['prop_cap_1972'],r['prop_cap_1985'],status,why])
    rules=json.loads((release/'delta.json').read_text())
    with (review/'실제_INI_변경.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['게임 경로','섹션','키','기존값','새 값'])
        for path,rule in rules.items():
            for fields in rule['fields']:w.writerow([path,*fields])
if __name__=='__main__':
    import sys
    render(*(Path(p) for p in sys.argv[1:]))
