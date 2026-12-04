"""Make a hash-verified copy/literal delta using aligned blocks in the known input."""
from pathlib import Path
from collections import defaultdict
import hashlib,struct,zlib,sys,json

def encode(src,dst):
    step=32
    index=defaultdict(list)
    for i in range(0,len(src)-step+1,step):
        key=src[i:i+step]
        if len(index[key])<12:index[key].append(i)
    out=bytearray(b'D482');i=literal=0
    while i+step<=len(dst):
        best=offset=0
        for j in index.get(dst[i:i+step],()):
            size=step
            while dst[i+size:i+size+1024]==src[j+size:j+size+1024] and i+size+1024<=len(dst) and j+size+1024<=len(src):size+=1024
            while i+size<len(dst) and j+size<len(src) and src[j+size]==dst[i+size]:size+=1
            if size>best:offset,best=j,size
        if not best:
            i+=1;continue
        if i>literal:out.extend(b'L'+struct.pack('<I',i-literal)+dst[literal:i])
        out.extend(b'C'+struct.pack('<II',offset,best));i+=best;literal=i
    if literal<len(dst):out.extend(b'L'+struct.pack('<I',len(dst)-literal)+dst[literal:])
    return zlib.compress(out,9)

def main():
    old,new,output=map(Path,sys.argv[1:]);output.mkdir(exist_ok=True,parents=True)
    builds={}
    for f in sorted(old.glob('*.dll')):
        s=f.read_bytes();d=(new/f.name).read_bytes()
        before=hashlib.sha256(s).hexdigest();after=hashlib.sha256(d).hexdigest()
        (output/(before+'.dz')).write_bytes(encode(s,d));builds[before]=after
    (output.parent/'builds.json').write_text(json.dumps(builds,indent=2))
if __name__=='__main__':main()
