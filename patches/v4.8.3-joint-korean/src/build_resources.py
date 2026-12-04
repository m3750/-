"""Extend the reviewed 1.0.4 dictionary and its presentation hooks."""
import base64
import collections
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
work = Path(sys.argv[1])
words = json.loads((here / 'briefing.json').read_text(encoding='utf8'))
words.update({
    'hull {0} of {1} in {2}':'{2}년 캠페인 명단 · {1}개 함명 중 {0}번째',
    'the one hull of the class in {0}':'{0}년 캠페인 명단 · 선택 가능한 함명 1개',
    ' {0} named hulls of the class in {1}: the one shown above is the one you add, unless a ship of your side already bears the name.':' {1}년 캠페인 기준 이 함급의 선택 가능한 함명은 {0}개입니다. 표시된 함명이 아군에 이미 있으면 다른 함명을 배정합니다.',
})
def enc(s):
    return base64.b64encode(s.encode()).decode()
def dec(s):
    return base64.b64decode(s).decode()
def formats(s):
    return collections.Counter(re.findall(r'\{\d+(?::[^}]*)?\}', s))
def wanted(k):
    return (
        'Core.Sim.ContactBriefing::' in k or 'Core.Sim.ContactBriefing+' in k or
        any(piece in k for piece in ('Core.Sim.Invasions::Describe','Core.Sim.Battles::EnemyAirfields|',
            'Core.Sim.Battles::DefencesAshore|','Core.Sim.Battles::<DefencesAshore>',
            'Core.Sim.BattleWeather::Describe|','Core.Sim.BriefingPaper::Body|','Core.Sim.Weather::Light|',
            'UI.Start.CareerSetupViewModel::ShipDetails|'))
    )
tree=ET.parse(work/'TranslationDictionary.104.xml')
root=tree.getroot()
methods={row.get('context'):row for row in root.findall('method')}
hits=[]; used=set()
for line in (work/'104.tsv').read_text(encoding='utf8').splitlines():
    k,_,*encoded=line.split('\t')
    if not wanted(k):continue
    names=collections.Counter(map(dec,encoded))
    for source,n in names.items():
        if source not in words:continue
        if not source or source=='s' and not ('Briefing::' in k or 'Battles::EnemyAirfields' in k):continue
        target=words[source]
        if formats(source)!=formats(target): raise ValueError((source,target))
        if k not in methods: methods[k]=ET.SubElement(root,'method',context=k)
        method=methods[k]
        prior=[el for el in method if el.get('source64')==enc(source)]
        for item in prior:method.remove(item)
        for index in range(n):
            ET.SubElement(method,'replace',source64=enc(source),target64=enc(target),occurrence=str(index),expected=str(n))
        hits.append((k,source,target)); used.add(source)
tree.write(work/'new104.xml',encoding='utf-8',xml_declaration=True)
screen=ET.parse(work/'Screen216.xml')
fields={
    'Start.CareerSetupViewModel':['DetailTitle','DetailClass','DetailSub','DetailText','HullLine','DeckLine'],
    'Start.ClassRow':['Name'], 'Strategy.ShipyardRow':['Name','Type'], 'Strategy.ProcurementViewModel':['DetailName','DetailType'],
    'Strategy.DetailLine':['Value']}
available={line.split('|')[0] for line in (work/'104.tsv').read_text().splitlines()}
existing={(row.get('o'),row.get('m')) for row in screen.getroot().findall('hook')}
for klass, props in fields.items():
    owner='DynamicCampaignMod.UI.'+klass
    for name in props:
        method='get_'+name
        assert owner+'::'+method in available, (owner,method)
        if (owner,method) not in existing:
            ET.SubElement(screen.getroot(),'hook',o=owner,m=method,action='text')
screen.write(work/'newScreen.xml',encoding='utf-8',xml_declaration=True)
(work/'applied.json').write_text(json.dumps(hits,ensure_ascii=False))
print(len(hits),'method/literal pairs;',len(used),'different originals;',len(set(k for k,_,_ in hits)),'methods')
