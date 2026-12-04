from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict
import gzip,re,sys
def records(text):
    section=''
    for line in text.splitlines():
        line=line.strip()
        if line.startswith('['):section=line.split(']')[0][1:].casefold()
        elif section=='systemnames' and '=' in line and not line.startswith((';','#')):
            key,val=line.split('=',1);key=key.strip().casefold();val=val.split('|')[0].strip()
            if re.fullmatch(r'[a-z0-9_.-]+',key) and val and len(val)<90 and key!=val.casefold() and '\t' not in val:yield key,val
def main():
    original,output,*archives=map(Path,sys.argv[1:])
    names=dict(records(original.read_text('utf-8-sig')));more=defaultdict(set)
    for archive in archives:
        with ZipFile(archive) as z:
            for name in z.namelist():
                if name.lower().endswith('/language_en/systemgroups.ini'):
                    for key,v in records(z.read(name).decode('utf-8-sig',errors='replace')):
                        if '�' not in v:more[key].add(v)
    for key,terms in more.items():
        if len(terms)==1:names.setdefault(key,next(iter(terms)))
    output.write_bytes(gzip.compress('\n'.join(k+'\t'+v for k,v in sorted(names.items())).encode(),mtime=0))
    print(len(names),{k:v for k,v in names.items() if k.startswith(('d17s_35ce','d17s_b60e','d17s_ccc24','eu_stir180'))})
if __name__=='__main__':main()
