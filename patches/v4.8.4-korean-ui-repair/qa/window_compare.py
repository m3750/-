import sys
from pathlib import Path
from xml.etree import ElementTree as E

base,fixed=map(Path,sys.argv[1:])
paths=sorted(p.name for p in base.glob('*.xaml'))
assert paths==sorted(p.name for p in fixed.glob('*.xaml')) and len(paths)>50
elements=0
bindings=0
for name in paths:
    original=list(E.parse(base/name).iter())
    current=list(E.parse(fixed/name).iter())
    assert len(original)==len(current),name
    for before,after in zip(original,current):
        assert before.tag==after.tag and before.attrib.keys()==after.attrib.keys(),name
        elements+=1
        for key,v in before.attrib.items():
            if v.startswith('{') or key.endswith('Command') or key.endswith('}Key') or key.endswith('}Name'):
                assert v==after.get(key),(name,key,v,after.get(key))
                bindings+=1
    if name.endswith('ShipyardWindow.xaml'):
        assert any(v=='유닛 도감' for e in current for v in e.attrib.values())
print(f'PASS {len(paths)} Korean windows match 2.2.16 structure, {elements} elements and {bindings} bindings/commands/keys/names')
