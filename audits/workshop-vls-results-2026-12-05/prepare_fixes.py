"""Write a review-only unified diff for four verified game data snapshots."""
import argparse
import difflib
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile

BASES={
    'usn_bb_iowa_(vls)':'d4d7a523b1400f6e935844cb51703251dc6abb613c2b42a6d85ba0b9ad5f33df',
    'usn_cgn_long_beach_(vls)':'5cf51fbe8001d0cf5fbda720fceca1cbf1ad941d0d3751614a8a5debe4289d31',
    'usn_dd_gearing_(vls)':'74b8a58eb186b2451157ec38bf590730e0b4bd3045307a0011fb65cf49db9b39',
    'usn_ff_knox_(vls)':'b34023e359aa33bff375fe83f2883f15fe1aba59416c59f3218e5455e12c5452',
}


def proposal(key,raw):
    if hashlib.sha256(raw).hexdigest()!=BASES[key]:
        raise ValueError('이후 버전은 새 대조가 필요합니다: '+key)
    text=raw.decode('utf-8')
    output=[]
    section=''
    changed=0
    for line in text.splitlines(keepends=True):
        header=re.match(r'^\[([^\]]+)\]',line)
        if header: section=header[1].lower()
        replacement=line
        if key=='usn_cgn_long_beach_(vls)' and section=='weaponmagazinemk41_mid':
            replacement=re.sub(r'^NumberOfAmmunitionTypes=4\b','NumberOfAmmunitionTypes=2',line)
        elif key=='usn_ff_knox_(vls)' and section=='weaponsystem1':
            replacement=re.sub(r'^NumberOfContainers=24\b','NumberOfContainers=32',line)
        elif key=='usn_dd_gearing_(vls)' and line.startswith('#!repeat '):
            replacement=line.replace(' x=0|0 ',' x=0|0|0|0 ')
        elif key=='usn_bb_iowa_(vls)' and section in ('weaponsystem3','weaponsystem4'):
            if line.startswith('ContainerGrid2_FirstModule='):
                replacement=line.replace('FirstModule=4','FirstModule=5')
            else:
                match=re.match(r'^Container(\d+)_(?:Hatch1|Vent)=VLS_R[sp]_(\d+)_',line)
                if match and 33<=int(match[1])<=64:
                    start,end=match.span(2)
                    replacement=line[:start]+str(int(match[2])+1)+line[end:]
        changed+=line!=replacement
        output.append(replacement)
    expected=130 if key=='usn_bb_iowa_(vls)' else 1
    if changed!=expected: raise ValueError('수정 행 수 확인 필요 '+key+' '+str(changed))
    return ''.join(output).encode('utf-8')


def build(source,output):
    diffs=[]
    seen=set()
    with ZipFile(source) as z:
        for n in z.namelist():
            path=Path(n);key=path.stem
            if path.parent.name!='vessels' or key not in BASES: continue
            if key in seen: raise ValueError('중복된 파일 '+key)
            seen.add(key)
            raw=z.read(n)
            new=proposal(key,raw)
            n='/'.join(path.parts[1:])
            diffs.extend(difflib.unified_diff(raw.decode('utf-8').splitlines(),new.decode('utf-8').splitlines(),
                        fromfile='a/'+n,tofile='b/'+n,lineterm='',n=1))
    if seen!=BASES.keys(): raise ValueError('예상한 게임 파일 누락')
    output.write_bytes(('\n'.join(diffs)+'\n').encode('utf-8'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('diff',type=Path)
    a=p.parse_args()
    build(a.archive,a.diff)
