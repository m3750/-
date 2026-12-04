"""Allow users of 4.8.3 to repair the Korean DLL directly."""
import hashlib
import json
import sys
from pathlib import Path
from make_delta import encode

def main(old_path,new_path,tools):
    previous=old_path.read_bytes()
    fixed=new_path.read_bytes()
    before=hashlib.sha256(previous).hexdigest()
    mapping=json.loads((tools/'builds.json').read_bytes())
    assert before not in mapping
    (tools/'delta'/(before+'.dz')).write_bytes(encode(previous,fixed))
    mapping[before]=hashlib.sha256(fixed).hexdigest()
    (tools/'builds.json').write_text(json.dumps(mapping,indent=2))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
