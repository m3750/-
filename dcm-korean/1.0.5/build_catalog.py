"""Generate the 1.0.5 translation delta from the two verified release inputs."""
from pathlib import Path
import argparse, base64, collections, hashlib, html, json, re, xml.etree.ElementTree as ET
HERE = Path(__file__).resolve().parent

def pairs(name):
    return [line.split('\t') for line in (HERE / (name+'.tsv')).read_text().splitlines() if line]

def enc(s):
    return base64.b64encode(s.encode('utf8')).decode('ascii')

def dec(s):
    return base64.b64decode(s).decode('utf8')

def record_asset(rows, name, src, changes):
    if not changes: return
    changes.sort()
    assert all(a[1] <= b[0] for a,b in zip(changes,changes[1:]))
    raw=src.encode()
    rows.append(['asset',name,hashlib.sha256(raw).hexdigest()])
    for start,end,new in changes:
        offset=len(src[:start].encode())
        rows.append(['edit',str(offset),str(len(src[start:end].encode())),enc(new)])

def view_changes(src, rules):
    changes=[]
    for tag in re.finditer(r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<([\w:.-]+)\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*>',src,re.S):
        if not tag[1]: continue
        for a in re.finditer(r'\s(Text|ToolTip|Header|Content)\s*=\s*"([^"]*)"',tag[0]):
            old=html.unescape(a[2])
            new=rules.get((tag[1].split(':')[-1], a[1], old))
            if not new or old==new or old.startswith('{'): continue
            changes.append((tag.start()+a.start(2),tag.start()+a.end(2),html.escape(new,quote=True)))
    return changes

def build(stock, views, dictionary, output):
    d=ET.parse(dictionary).getroot()
    rows=[]; locations=collections.defaultdict(dict)
    for x in d.find('xaml'):
        locations[x.get('resource')][x.get('element'),x.get('attribute'),dec(x.get('source64'))]=dec(x.get('target64'))
    for english,korean in pairs('situation'):
        for tag in ('TextBlock','Button','Border','Grid','StackPanel'):
            for attr in ('Text','ToolTip','Content'):
                locations['SituationTab.xaml'][tag,attr,english]=korean
    counts={}
    for f in sorted(views.glob('*.xaml')):
        src=f.read_bytes().decode('utf-8-sig')
        changes=view_changes(src,locations[f.name])
        if changes:
            after=src
            for start,end,new in reversed(changes): after=after[:start]+new+after[end:]
            # Compare elements, bindings and control properties before accepting the delta.
            a=list(ET.fromstring(src).iter()); b=list(ET.fromstring(after).iter())
            assert len(a)==len(b)
            for x,y in zip(a,b):
                assert x.tag==y.tag and x.attrib.keys()==y.attrib.keys() and x.text==y.text
                for k in x.attrib:
                    if x.attrib[k]!=y.attrib[k]: assert k in ('Text','ToolTip','Header','Content') and not x.attrib[k].startswith('{')
            record_asset(rows,f.name,src,changes)
            counts[f.name]=len(changes)
    def section(k):
        return {dec(x.get('source64')):dec(x.get('target64')) for x in d.find("map[@name='%s']"%k)}
    titles=section('title'); briefs=section('briefing')
    for f in sorted(stock.glob('dynamic_campaigns/*/campaign.json')):
        c=json.loads(f.read_text('utf-8-sig'))
        rows.append(['menu',c['id'],f.parent.name,enc(c['name']),enc(titles[c['name']]),enc(c['description']),enc(briefs[c['description']])])
    # Checked against the literal assembled by CampaignMenuPatch.EditorEntry().
    rows.append(['editorbrief',enc("Make your own campaign, or change a copy of one of the mod's.<LineBreak/><LineBreak/>PLAY opens the campaign editor in your browser (on this computer only). The game stays here. What you save shows in this menu the next time it opens."),enc("새 캠페인을 만들거나 기존 캠페인의 사본을 편집할 수 있습니다.<LineBreak/><LineBreak/>플레이를 누르면 이 컴퓨터의 브라우저에서 편집기가 열립니다. 게임은 이 화면에 그대로 있고, 저장한 캠페인은 다음에 이 메뉴를 열면 나타납니다.")])
    for m,x,y in pairs('reports'):
        assert sorted(re.findall(r'\{\d+\}',x))==sorted(re.findall(r'\{\d+\}',y))
        rows.append(['literal',m,enc(x),enc(y)])
    intel = {v['key']:v['text'] for v in json.loads((stock/'texts/intel.json').read_text(encoding='utf-8-sig'))['sentences']}
    translations=dict(pairs('intel'))
    assert intel.keys()==translations.keys()
    for key,old in intel.items():
        new=translations[key]
        assert sorted(re.findall(r'\{[^{}]+\}',old))==sorted(re.findall(r'\{[^{}]+\}',new)),key
        rows.append(['intel',enc(old),enc(new)])
    maps=dict(pairs('editor'))
    src=(stock/'editor/index.html').read_bytes().decode()
    changes=[]
    for m in re.finditer(r'>([^<>]+)<|(?:title|placeholder)="([^"]+)"',src):
        g=1 if m[1] is not None else 2
        if m[g] in maps: changes.append((*m.span(g),maps[m[g]]))
    assert set(maps)=={src[a:b] for a,b,_ in changes}
    i=src.index('<html lang="en">')+len('<html lang="');changes.append((i,i+2,'ko'))
    record_asset(rows,'index.html',src,changes)
    counts['index.html']=len(changes)
    src=(stock/'editor/app.js').read_bytes().decode()
    start=src.index('const TOOLS = [');end=src.index('function buildRail()',start)
    changes=[]
    for old,new in pairs('rail'):
        literal=old.replace("'","\\'")
        matches=list(re.finditer(re.escape("'"+literal+"'"),src[start:end]))
        assert len(matches)==1,(old,len(matches))
        i=start+matches[0].start()+1;changes.append((i,i+len(literal),new))
    start=src.index('function stats()');end=src.index('function saveTitle()',start)
    for old,new in pairs('browser_status'):
        literal=old.replace("'","\\'")
        matches=list(re.finditer(re.escape("'"+literal+"'"),src[start:end]))
        assert len(matches)==1,(old,len(matches))
        i=start+matches[0].start()+1;changes.append((i,i+len(literal),new))
    record_asset(rows,'app.js',src,changes);counts['app.js']=len(changes)
    labels=dict(pairs('panels'))
    panel_count=0
    for path in sorted((stock/'editor/panels').glob('*.js')):
        src=path.read_bytes().decode()
        changes=[]
        # Only field captions, literal HTML headings, and confirmed panel titles.
        for match in re.finditer(r"\bfield\(\s*'([^'\n]+)'|<h[234]>([A-Za-z][^<`$\n]+)</h[234]>",src):
            g=1 if match[1] is not None else 2
            if match[g] in labels: changes.append((*match.span(g),labels[match[g]]))
        if path.name not in ('tables.js','kit.js','texts.js'):
            tools=dict(pairs('rail'));tools.update(labels);tools['Check']='검사'
            for match in re.finditer(r"^  title: '([^'\n]+)',",src,re.M):
                if match[1] in tools: changes.append((*match.span(1),tools[match[1]]))
        record_asset(rows,'panels/'+path.name,src,changes)
        panel_count+=len(changes)
    print('panel captions',panel_count)
    output.write_text(''.join('\t'.join(row)+'\n' for row in rows),encoding='utf8')
    print('XAML',len(counts)-2,sum(n for f,n in counts.items() if f.endswith('.xaml')),'situation',counts.get('SituationTab.xaml'),'editor',counts['index.html'],counts['app.js'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('stock','views','dictionary','output'): p.add_argument(k,type=Path)
    build(**vars(p.parse_args()))
