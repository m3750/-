from pathlib import Path
from zipfile import ZipFile
import hashlib,json,subprocess,sys,io
sys.path.insert(0,'release_test/DCM90s_4.8.8/tools')
from delta import expand
root=Path('beta001')
work=root/'work'
def sha(b):return hashlib.sha256(b).hexdigest()
def archive(ver):
    if ver=='488':return next(Path('/mnt/data').glob('*4.8.8*.zip'))
    return next(Path('research490/inputs').glob('*'+'.'.join(ver)+'*.zip'))
def manifest(z,name):
    return json.loads(z.read(next(n for n in z.namelist() if n.endswith('/tools/'+name))))
def main():
    known=json.loads(Path('research490/kit/tools/hosts.json').read_text())
    def link(old,new):
        if old in known and known[old]!=new:raise ValueError((old,new,known[old]))
        known[old]=new
    wanted='1872d1c3011c'
    with ZipFile(archive('480')) as z:
        table=manifest(z,'builds.json')
        base={Path(n).name:z.read(n) for n in z.namelist() if '/tools/data/' in n}
    blobs=dict(base)
    for cap,(old,b) in enumerate(base.items()):
        dst=sha(Path(f'research490/work/{cap}-490.dll').read_bytes())
        link(old,dst);link(dst,dst)
        for k,v in table.items():
            if v==old:link(k,dst)
    for ver,table_name in [('472','builds.json'),('482','builds.json'),('484','builds.json'),('486','hosts.json'),('488','hosts.json')]:
        with ZipFile(archive(ver)) as z:
            table=manifest(z,table_name)
            for k,v in table.items():
                if k in known:link(v,known[k])
                elif v in known:link(k,known[v])
                if k in blobs and any(n.endswith('/'+k+'.dz') for n in z.namelist()):
                    f=work/'mapping.dz';f.write_bytes(z.read(next(n for n in z.namelist() if n.endswith('/'+k+'.dz'))))
                    buf=expand(blobs[k],f);assert sha(buf)==v;blobs[v]=buf
            for n in z.namelist():
                if '/tools/data/' in n:
                    buf=z.read(n);blobs[sha(buf)]=buf
    early={}
    for osver,pattern,steps in [('472','*4.7.2_FleetFix*',['00_fleet']),('471','*4.7.1_UnitFix*',['00_units','00_fleet'])]:
        with ZipFile(next((root/'history').glob(pattern))) as z:
            table=manifest(z,'manifest.json')['dll']
            for old,new in table.items():
                link(old,known[new]);early[old]=steps
                if new not in blobs:
                    blobs[new]=z.read(next(n for n in z.namelist() if n.endswith('/'+new)))
    with ZipFile(next((root/'history').glob('*4.7.0_Research*'))) as z:
        for i in z.infolist():
            if i.file_size<500000 or i.file_size>9000000:continue
            with z.open(i) as f:
                if f.read(2)!=b'MZ':continue
            b=z.read(i);h=sha(b)
            if h in known:
                blobs[h]=b
                if h in early and len(early[h])==2:(work/'official470.dll').write_bytes(b)
    # Previous three-ship installer accepted several sequences and preserved the original preset.
    for d,b in list(blobs.items()):
        if d not in known:continue
        src=work/'seed.dll';out=work/'three.dll';src.write_bytes(b)
        p=subprocess.run(['/tmp/air489/mono','three489/kit/tools/ExtendRoster.exe',str(src),str(out),'three489/kit/tools/wide.tsv'],capture_output=True)
        if p.returncode==0:
            key=sha(out.read_bytes())
            link(key,known[d])
            if d in early:early[key]=early[d]
            if key.startswith(wanted):
                (work/'reported.dll').write_bytes(out.read_bytes())
                print('reported derived from',d,flush=True)
        if d.startswith(wanted):(work/'reported.dll').write_bytes(b)
    (root/'kit/tools/early.json').write_text(json.dumps(early,indent=1)+'\n')
    target=root/'kit/tools/hosts.json';target.write_text(json.dumps(known,indent=1)+'\n')
    print('mapped',len(known),'reported',[(k,v) for k,v in known.items() if k.startswith(wanted)],flush=True)
if __name__=='__main__':main()
