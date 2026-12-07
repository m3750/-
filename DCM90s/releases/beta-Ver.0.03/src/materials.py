"""Resolve complete hull material sets from the player's installed Steam Workshop providers."""
import json
import struct
import zlib
from pathlib import Path
from core import sha
from locations import steam

def png_ok(path):
    try:
        with path.open('rb') as f:
            if f.read(8) != b'\x89PNG\r\n\x1a\n': return False
            first = True
            while True:
                header = f.read(8)
                if len(header) != 8: return False
                n, tag = struct.unpack('>I4s', header)
                if n > 64 * 1024 * 1024: return False
                data, crc = f.read(n), f.read(4)
                if len(data) != n or len(crc) != 4 or zlib.crc32(tag + data) != int.from_bytes(crc,'big'): return False
                if first:
                    if tag != b'IHDR' or n != 13 or not all(struct.unpack('>II',data[:8])): return False
                    first=False
                if tag == b'IEND': return n == 0 and not f.read(1)
    except OSError: return False

def material_sets(assets, folders=None):
    info=json.loads(Path(__file__).with_name('hulls.json').read_bytes())
    if folders is None:
        apps=[p for p in assets.parents if p.name.lower()=='steamapps']+[p/'steamapps' for p in steam()]
        folders=list(dict.fromkeys(p/'workshop/content/1286220' for p in apps))
    mod=assets/'DCM_UnitUnlock_Kotlin'
    edits={};notes=[]
    for name,sources in info.items():
        for source in sources:
            files=source['files']; proposed={}
            for rel,size,digest in files:
                dst=mod/rel
                def valid(p):
                    return p.is_file() and (sha(p)==digest if digest else png_ok(p))
                if valid(dst):continue
                # A differing nonempty material may come from a deliberate custom texture pack.
                if dst.is_file() and digest and dst.stat().st_size:break
                found=next((p for root in folders for p in [root/source['ws']/rel] if p.is_file()
                            and p.stat().st_size==size and valid(p)),None)
                if found is None:break
                proposed[rel]=found
            else:
                edits.update(proposed);break
        else:notes.append('함체 재질 확인 필요 · '+name+' · 워크숍 '+', '.join(s['ws'] for s in sources))
    return edits,notes
