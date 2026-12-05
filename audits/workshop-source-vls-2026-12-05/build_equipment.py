"""Prepare Korean strings for equipment resources from the supplied first-batch packs."""
import argparse
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from build_review import sections

HERE=Path(__file__).resolve().parent


def store_name(key):
    bomb=re.fullmatch(r'swe_ls_(bomb(100|250|500|600)|sb61)(?:_([xpq])(\d+))?',key)
    if bomb:
        mass=bomb[2] or '120'
        count={'p':'2','q':'4','x':'1'}.get(bomb[3],'1')
        title='sb m/61' if bomb[1]=='sb61' else mass+'kg 폭탄'
        if count!='1': title+=' ×'+count
        return title+','+mass+'kg 항공폭탄,폭탄,란센의 '+count+'발 폭장 구성이다.'
    rocket=re.fullmatch(r'swe_ls_(rak145|srak15|rak180)(?:_x(\d+)(?:_\d+)?)?',key)
    if rocket:
        name={'rak145':'psrak m/49B','srak15':'srak m/51','rak180':'hpsrak m/49B'}[rocket[1]]
        num=rocket[2] or '1'
        title=name if num=='1' else name+' ×'+num
        return title+','+name+' 항공 로켓,로켓,란센의 '+num+'발 로켓 구성이다.'
    raise ValueError('번역 누락 '+key)


def build(source,dest):
    dest.mkdir(exist_ok=True,parents=True)
    names=dict(line.split('\t',1) for line in (HERE/'equipment_ko.tsv').read_text(encoding='utf-8').splitlines())
    data=defaultdict(lambda:defaultdict(dict))
    with ZipFile(source) as archive:
        for n in sorted(archive.namelist()):
            p=PurePosixPath(n)
            if p.parent.name!='language_en': continue
            cat=next((s for s in ('ammunition_names','loadout_names','systemgroups','nations') if p.name.endswith(s+'.ini')),None)
            if not cat: continue
            for section, fields in sections(archive.read(n)).items():
                for key,value in fields.items():
                    if section.casefold()=='ammunitionnames_nato' and value=='AT-2C,Swatter': ko='AT-2C,스와터'
                    elif key in names: ko=names[key]
                    else: ko=store_name(key)
                    if key in data[cat][section] and data[cat][section][key]!=ko:
                        raise ValueError('번역 충돌 '+key)
                    data[cat][section][key]=ko
    for cat,mapping in data.items():
        lines=['#!extend language_ko/'+cat+'.ini','']
        for section,fields in mapping.items():
            lines+=['['+section+']',*(key+'='+value for key,value in fields.items()),'']
        (dest/('dcm90_batch1_'+cat+'.ini')).write_bytes(('\r\n'.join(lines)+'\r\n').encode('utf-8'))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('sources',type=Path);p.add_argument('destination',type=Path)
    args=p.parse_args()
    build(args.sources,args.destination)
