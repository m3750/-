"""Build per-version opening deltas. Supply the verified previous host DLL folders."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from make_delta import encode

def main(out,runner,patcher,legacy,core,folders):
    out=Path(out);(out/'delta').mkdir(exist_ok=True,parents=True)
    supported={}
    with tempfile.TemporaryDirectory() as temp:
        for folder in folders:
            for src in sorted(Path(folder).glob('*.dll')):
                data=src.read_bytes();old=hashlib.sha256(data).hexdigest()
                if old in supported:continue
                dest=Path(temp)/'patched.dll'
                subprocess.run([runner,patcher,legacy,core,str(src),str(dest)],check=True)
                new=dest.read_bytes()
                (out/'delta'/(old+'.dz')).write_bytes(encode(data,new))
                supported[old]=hashlib.sha256(new).hexdigest()
    if not supported:raise ValueError('No input hosts')
    (out/'hosts.json').write_text(json.dumps(supported,indent=1)+'\n')
if __name__=='__main__':main(*sys.argv[1:6],sys.argv[6:])
