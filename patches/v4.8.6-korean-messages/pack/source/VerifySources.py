"""Check the embedded Korean dictionary against the real DCM instruction literals."""
import base64
from collections import Counter
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

catalog, rules, embedded = map(Path,sys.argv[1:])
decode=lambda s:base64.b64decode(s).decode()
methods={}
for line in catalog.read_text().splitlines():
    key, _, *terms=line.split("\t")
    methods[key]=Counter(map(decode,terms))
tree=ET.parse(embedded)
values={method.get('context'):method for method in tree.getroot().findall("method")}
n=0
for line in rules.read_text().splitlines():
    key,src,dst=(decode(field) for field in line.split("\t"))
    count=methods[key][src]
    rows=[x for x in values[key].findall('replace') if decode(x.get("source64"))==src]
    assert count and sorted(int(x.get('occurrence')) for x in rows)==list(range(count))
    assert all(int(x.get('expected'))==count and decode(x.get('target64'))==dst for x in rows)
    n+=1
print(f"PASS {n} original method/literal pairs checked against the extracted shipping dictionary.")
