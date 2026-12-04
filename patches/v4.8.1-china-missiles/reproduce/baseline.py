"""Update only verified installed unit definitions, along with their registry fingerprints."""
import json
import re
from pathlib import Path
from locale_ini import decode

def tuned(data, edits):
    text,bom,codec=decode(data)
    section=''
    result=[]
    for line in text.splitlines(keepends=True):
        header=re.match(r'^\s*\[([^\]]+)\]',line)
        if header:
            section=header[1].lower()
        else:
            field=re.match(r'^(\s*([\w]+)\s*=\s*)([+-]?\d+(?:\.\d*)?)(?=\s|/|;|$)',line)
            rule=edits.get(section+'.'+field[2].lower()) if field else None
            if rule and float(field[3])==rule[0]:
                line=line[:field.start(3)]+format(rule[1],'.10g')+line[field.end(3):]
        result.append(line)
    return bom+''.join(result).encode(codec)
