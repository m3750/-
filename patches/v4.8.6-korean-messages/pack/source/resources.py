"""Extend only display-oriented literals and string properties of the supported DCM build."""
import base64
import collections
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

src = Path(__file__).resolve().parent
previous, work = map(Path, sys.argv[1:3])
enc = lambda s: base64.b64encode(s.encode()).decode()
dec = lambda s: base64.b64decode(s).decode()
inputs = {}
for line in (previous / '104.tsv').read_text().splitlines():
    key, digest, *literals = line.split('\t')
    inputs[key] = (digest, collections.Counter(map(dec, literals)))
dictionary = ET.parse(previous / 'new104.xml')
known = {m.get('context'):m for m in dictionary.getroot().findall('method')}
applied = []
for line in (src/'literals.tsv').read_text().splitlines():
    if not line or line.startswith('#'): continue
    if line.startswith('['):
        methods = ['DynamicCampaignMod.' + token for token in line[1:-1].split(',')]
        continue
    original, translated = line.split('\t')
    fields = lambda s: sorted(re.findall(r'\{\d+(?::[^}]*)?\}', s))
    assert fields(original) == fields(translated), (original, translated)
    for method in methods:
        hits = [(k, counter[original]) for k, (_,counter) in inputs.items()
                if k.split('|')[0] == method and counter[original]]
        assert hits, (method, original)
        for k, count in hits:
            if k not in known:
                known[k] = ET.SubElement(dictionary.getroot(), 'method', context=k)
            group = known[k]
            for e in group.findall('replace'):
                if e.get('source64') == enc(original): group.remove(e)
            for i in range(count):
                ET.SubElement(group, 'replace', source64=enc(original), target64=enc(translated),
                              occurrence=str(i), expected=str(count))
            applied.append((k,original,translated))
dictionary.write(work/'TranslationDictionary.104.xml', encoding='utf-8', xml_declaration=True)

screen = ET.parse(previous/'newScreen.xml')
exists = {(e.get('o'),e.get('m')) for e in screen.getroot().findall('hook')}
windows = previous / 'windows-built'
names = set()
for name in ['BattleViewer', 'AwayReport', 'BattleReport', 'MessagesWindow', 'AutoResolve','FastForwardBanner']:
    names.update(re.findall(r'(?:Text|Content|ToolTip)="\{Binding (\w+)',(windows/(name+'.xaml')).read_text()))
added = []
fingerprints_path = work/'fingerprints.tsv'
fingerprints = {}
if fingerprints_path.exists():
    for line in fingerprints_path.read_text().splitlines():
        owner, method, value = line.split('\t')
        fingerprints[(owner,method)] = value
wanted = []
for k, (digest, _) in inputs.items():
    member, signature = k.rsplit('|',1)
    owner, method = member.split('::',1)
    if not (owner.startswith('DynamicCampaignMod.UI.Viewer.') or owner.startswith('DynamicCampaignMod.UI.Report.') or
            re.search(r'\.UI\.Strategy\.(?:Message(?:sViewModel|Row|Day)|LogLine)$',owner) or
            'AutoResolve' in owner or 'FastForwardBanner' in owner):
        continue
    if not (method.startswith('get_') and method[4:] in names and signature.endswith(';string()')):continue
    wanted.append((owner,method))
    if (owner,method) in exists:continue
    ET.SubElement(screen.getroot(),'hook',o=owner,m=method,action='text',h=fingerprints.get((owner,method),''))
    added.append(member)
for e in screen.getroot().findall('hook'):
    if e.get('action')=='paragraphs': wanted.append((e.get('o'),e.get('m')))
(work/'members.tsv').write_text(''.join(o+'\t'+m+'\n' for o,m in sorted(set(wanted))))
screen.write(work/'Screen216.xml',encoding='utf-8',xml_declaration=True)
(work/'applied.tsv').write_text(''.join('\t'.join(map(enc, row))+'\n' for row in applied))
print('strings/methods:',len(applied),len(set(r[0] for r in applied)),'new display getters:',len(added))
