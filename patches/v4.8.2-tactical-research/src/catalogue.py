"""Build the lookup catalogue from v4.8.0 metadata and its supplier inventory."""
import csv,gzip,io,json,sys
from pathlib import Path
from zipfile import ZipFile
from collections import defaultdict,Counter
from PIL import Image

def main():
    base,registry,inventory,output=map(Path,sys.argv[1:5])
    output.mkdir(parents=True,exist_ok=True)
    cat=json.loads((base/'pictures.json').read_bytes());sup=json.loads((base/'suppliers.json').read_bytes())
    known={r[0] for r in csv.reader(registry.open(),delimiter='\t') if len(r)==10}
    source=defaultdict(dict)
    with ZipFile(inventory) as z:
        for r in csv.reader(io.TextIOWrapper(z.open('전체파일목록.csv'),encoding='utf-8-sig')):
            if len(r)<4:continue
            rel=r[2].replace('\\','/');p=Path(rel)
            if '/ui/profiles/' in ('/'+rel.lower()) and p.suffix.lower()=='.png':
                source[p.stem.lower()][r[1]]=rel
    result={};counts=Counter()
    for k,(kind,raw,h,src,peers) in sorted(cat.items()):
        raw=raw or k
        by=sup.get(k,[])
        same=[]
        if raw.endswith('_early') and 'burke_f2a_' in raw:same=[raw[:-6]]
        providers=list(dict.fromkeys(by+[s for s,path,_ in src if Path(path).stem.lower()==raw]))
        exact=[[s,source[raw][s]] for s in providers if s in source[raw]]
        samehull=[[s,source[n][s]] for n in same for s in providers if s in source[n]]
        result[k]=[raw,h,exact,samehull,kind,k in known]
        if k in known:counts['등록']+=1;counts['제작자 경로 확인' if exact else '설치본 확인 필요']+=1
    (output/'assets.json.gz').write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    aliases='\n'.join(k+'\t'+v[0] for k,v in result.items() if k!=v[0])
    (output/'aliases.tsv.gz').write_bytes(gzip.compress(aliases.encode(),mtime=0))
    print(dict(counts),len(result))
if __name__=='__main__':main()
