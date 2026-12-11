"""Build and round-trip check a game-data delta from the reviewed 90s text dump."""
import json
import re
import sys
from pathlib import Path
top=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(top if (top/'ini_delta.py').is_file() else top/'release'))
from ini_delta import edit,canonical

def build(root):
    rules={}
    def record(path, changes):
        raw=path.read_bytes()
        result=edit(raw,changes)
        assert edit(result,changes,reverse=True)==raw
        rules[path.relative_to(root).as_posix()]={'source':canonical(raw),'result':canonical(result),'fields':changes}
    for path in sorted((root/'vessels').glob('*.ini')):
        name=path.stem
        if not re.match(r'^d9_(?:review_\d+_plan_|plan_)',name) or name.endswith('_variants'):continue
        match=re.search(r'type_(055|052[bcd]|054a)(?:_|$)',name)
        if not match or '055_late' in name or '055_2026' in name:continue
        limit={'055':'30.0','052b':'29.0','052c':'30.0','052d':'30.0','054a':'27.0'}[match[1]]
        old=re.findall(rb'(?m)^MaxForwardVelocity=([\d.]+)',path.read_bytes())
        if len(old)!=1:raise ValueError(path)
        if float(old[0])>float(limit):
            record(path,[['Physics','MaxForwardVelocity',old[0].decode(),limit]])
    for unit,old in {'d9_review_1563_plaaf_j-16':'2.4','d9_plaaf_j-16_390a0a_e':'2.4','d9_review_1565_plaaf_j-20a':'2.5'}.items():
        record(root/'aircraft'/(unit+'.ini'),[['Performance','MachLimit',old,'2.0'],['Performance','SpeedAndRange_Afterburner',old+',0.4','2.0,0.4']])
    for ids,old,new,reference in [
        ('plan_hhq-9b d17a_23d3b96f187725c2f1','245.0','160.0','plan_hhq_9b'),
        ('plan_yj18 plan_yj-18 plan_yj18_sub d17a_1d44b99790b6ce0287 d17a_46a40a49fa12ca3880','351.3','290.0','plan_yj-18a')]:
        unchanged=(root/'ammunition'/(reference+'.ini')).read_bytes()
        assert re.search(rb'(?m)^MaxLaunchRange='+re.escape(new.encode())+rb'\s',unchanged)
        for unit in ids.split():
            record(root/'ammunition'/(unit+'.ini'),[['Guidance','MaxLaunchRange',old,new]])
    # Two previously shipped copies have a distinct stock value for this entry.
    rules['vessels/d9_plan_type_052c_7f6201_e.ini']['known_sources'] = {
        'a8cdcefe2b8e449516907597dc835ce6cfcb6374bf15f2cd99a6d517a75e4c72': [['Physics', 'MaxForwardVelocity', '33.0', '30.0']],
        '901d4fa9c701d1a7a32ac325c96c84cb1f5f7464de8b98cdee420987c979ac8a': [['Physics', 'MaxForwardVelocity', '33.0', '30.0']],
    }
    return rules
if __name__=='__main__':
    rules=build(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(rules,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(rules),'files;',sum(len(x['fields']) for x in rules.values()),'edits')
