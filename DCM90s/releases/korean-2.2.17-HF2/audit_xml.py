"""Compare the five embedded translation resources in order, including metadata and placeholders."""
from base64 import b64decode
from collections import Counter
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

FIELD = re.compile(r"(?<!\{)\{([\w.]+)(?:,[+-]?\d+)?(?::[^{}]*)?\}(?!\})")
def audit(old, new):
    sources = set()
    unique_edits = set()
    per_resource = {}
    besides = 0
    risks = []
    formats = set()
    samples = {}
    for left in sorted(old.glob('*.xml')):
        count = changed = 0
        aroot = ET.parse(left).getroot()
        broot = ET.parse(new/left.name).getroot()
        for a, b in zip(aroot.iter(), broot.iter(), strict=True):
            x, y = dict(a.attrib), dict(b.attrib)
            def content(s):
                return s if s and s.strip() else ''
            assert (a.tag,len(a),content(a.text),content(a.tail)) == (b.tag,len(b),content(b.text),content(b.tail))
            if a.tag in ('entry','replace','v','p','r') and ('target64' in x or 't' in x):
                key = 'target64' if 'target64' in x else 't'
                src_key = 'source64' if 'source64' in x else 's'
                def read(value):
                    return b64decode(value,validate=True).decode('utf8') if key=='target64' or a.tag=='v' else value
                src = read(x[src_key])
                t0, t1 = read(x.pop(key)), read(y.pop(key))
                count += 1
                sources.add(src)
                besides += '{besides}' in t1
                if t0 != t1:
                    changed += 1
                    unique_edits.add((src,t0,t1))
                    if Counter(FIELD.findall(t0)) != Counter(FIELD.findall(t1)) or (t0.count('{'),t0.count('}'))!=(t1.count('{'),t1.count('}')):
                        risks.append((left.name,src,t0,t1))
                    of, nf = re.findall(r'\{[^{}]*\}',t0),re.findall(r'\{[^{}]*\}',t1)
                    if of != nf: formats.add((tuple(of),tuple(nf)))
                    if src in ('BACK','Green','Cairo–Suez road') or '카이로' in t1 and '수에즈' in t1: samples[src]=t1
            assert x == y, (left.name,a.tag,x,y)
        per_resource[left.name]={'entries':count,'changed':changed}
    return {'per_resource':per_resource,'total':sum(v['entries'] for v in per_resource.values()),
            'changed':sum(v['changed'] for v in per_resource.values()),'unique_source':len(sources),
            'unique_edits':len(unique_edits),'besides':besides,'placeholder_risks':risks,
            'format_changes':sorted(formats),'samples':samples}

if __name__ == '__main__':
    print(json.dumps(audit(*map(Path,sys.argv[1:])),indent=2,ensure_ascii=False))
