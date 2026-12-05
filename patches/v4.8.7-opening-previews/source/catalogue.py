"""Collect the verified images from the previous public-facing local patch archives."""
import hashlib,json,gzip,zipfile
from pathlib import Path
import sys
def collect(tools,bank,actors,prev,bases):
    with zipfile.ZipFile(bank) as z:
        for n in z.namelist():
            if '/tools/art/' in n:
                h=n.split('/')[-1];data=z.read(n)
                if hashlib.sha256(data).hexdigest()!=h:raise ValueError(n)
                (tools/'art'/h).write_bytes(data)
        legacy=json.loads(z.read('DCM90s_v4.8.0/tools/local_previews.json'))
    c=json.loads(gzip.decompress(actors.read_bytes()))
    def add(z,path,key,alias=None,kind='ship'):
        data=z.read(path);h=hashlib.sha256(data).hexdigest()
        (tools/'art'/h).write_bytes(data)
        for k in [key,alias]:
            if k:
                record=c.setdefault(k,[key,'',[],[],kind,k!=key]);record[1]=h
    with zipfile.ZipFile(prev) as z:
        d='DCM90s_v4.8.5/tools/'
        for row in json.loads(z.read(d+'variants.json')):
            add(z,d+'profiles/'+row['art_file'],row['raw'],row['alias'])
        add(z,d+'profiles/ohio_ssbn.png','brs_usn_ssbn_alabama','d9_review_053_brs_usn_ssbn_alabama','sub')
        add(z,d+'profiles/bunker_hill_2024.png','usn_cg_bunker_hill_vls_2024_late','d9_review_856_usn_cg_bunker_hill_vls_2024_late')
    with zipfile.ZipFile(bases) as z:
        for n in z.namelist():
            if '/tools/captures/' in n and n.endswith('.png'):add(z,n,Path(n).stem)
    (tools/'legacy.json').write_text(json.dumps(legacy))
    (tools/'assets.json.gz').write_bytes(gzip.compress(json.dumps(c,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':collect(*map(Path,sys.argv[1:]))
