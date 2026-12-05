"""Each legacy migration has its own locale parser. Run each in its own interpreter."""
import json
from pathlib import Path
import sys

tools=Path(__file__).resolve().parent
sys.path.insert(0,str(tools))
from core import sha,target,atomic

def run(step,mod,report):
    if step=='10_pair':
        import pair_assets, registry
        changes,notes,expected=pair_assets.assemble(mod)
        additions=[s.split('\t') for s in (tools/'pair_registry.tsv').read_text('utf8').splitlines()]
        key='dcm90_registry.tsv'
        raw=(mod/key).read_bytes()
        data=registry.registry_bytes(raw,additions)
        if raw!=data:
            changes[key],expected[key]=data,sha(raw)
    else:
        folder=tools/'steps'/step
        sys.path.insert(0,str(folder))
        if step=='07_helo':
            from helicopter import plan
            changes,expected={},{}
            def put(path,data):
                old=sha(path) if path.is_file() else None
                if old!=sha(data):
                    key=path.relative_to(mod).as_posix()
                    changes[key],expected[key]=data,old
            notes=plan(mod,put)
        else:
            from repair import assemble
            result=assemble(mod)
            if step in ('00_units','00_fleet'):
                changes,notes=result
                expected={key:sha(mod/key) if (mod/key).is_file() else None for key in changes}
            else:
                changes,notes,expected=result
    saved={}
    # Some migrations use another image in the same stage as an input. Snapshot sources first.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=report.parent) as cache:
        frozen={}
        for key,data in changes.items():
            p=target(mod,key)
            old=sha(p) if p.is_file() else None
            if expected[key]!=old:raise ValueError('작업본 파일 지문 불일치 · '+key)
            h=sha(data)
            if old!=h:
                entry=Path(cache)/h
                if not entry.exists():atomic(entry,data)
                frozen[key]=entry
                saved[key]=old
        for key,data in frozen.items():atomic(target(mod,key),data)
    report.write_text(json.dumps([saved,notes],ensure_ascii=False),'utf8')

if __name__=='__main__':
    try:run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
    except (ValueError,OSError,KeyError) as ex:
        print(str(ex),file=sys.stderr)
        sys.exit(1)
