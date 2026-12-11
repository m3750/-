"""Build the overlay only. Supply legally installed game and loader references."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent

def build(compiler,refs,out):
    out.mkdir(parents=True,exist_ok=True)
    common=[str(compiler),'-langversion:7.2','-optimize+','-target:library']
    for name in ['netstandard.dll','AnchorChain.dll','BepInEx.dll','UnityEngine.CoreModule.dll','0Harmony.dll']:
        common.append('-r:'+str(refs/name))
    def compile(name,files,extra=()):
        dest=out/('DCM90s.'+name+'105.dll')
        subprocess.run(common+list(extra)+['-out:'+str(dest)]+[str(p) for p in files],check=True)
        return dest
    contract=compile('Contract',[HERE/'Compat.cs'])
    depends=['-r:'+str(contract)]
    yards=compile('AlliedYards',[HERE/'AlliedYards.cs'],depends)
    compile('Captains',[HERE/'MinorPolicy.cs'],depends+['-resource:'+str(HERE/file)+','+file for file in ['minor_fees.tsv','pools.tsv']])
    compile('Tiger',[HERE/'Tiger105.cs'],depends)
    compile('Deck',[HERE/'Nimitz105.cs'],depends)
    with TemporaryDirectory() as tmp:
        source=Path(tmp)/'OrderGate.cs'
        source.write_text((HERE/'OrderGate04.cs').read_text().replace('REVIEWED_YARDS_SHA',hashlib.sha256(yards.read_bytes()).hexdigest()),encoding='utf8')
        compile('Orders',[source,HERE/'Quotes.cs'])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--compiler',default=shutil.which('mcs') or 'mcs')
    parser.add_argument('--refs',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();build(args.compiler,args.refs.resolve(),args.out.resolve())
