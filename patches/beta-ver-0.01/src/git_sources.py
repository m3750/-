import json
from pathlib import Path
r=Path('beta001')
sources={}
for sub in ('src','qa'):
    for p in (r/sub).glob('*.py'):
        sources[sub+'/'+p.name]=p.read_text()
for p in (r/'kit').rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts:continue
    path=p.relative_to(r/'kit')
    if path.parts[0]=='runtime' or len(path.parts)>2 and path.parts[1]=='steps':continue
    if p.suffix in ('.py','.cmd','.txt') or p.name in ('hosts.json','early.json','pair_registry.tsv'):
        sources['kit/'+path.as_posix()]=p.read_text()
sources['README.md']=(r/'kit/사용법.txt').read_text()
sources['원본안내.txt']=(r/'원본안내.txt').read_text()
sources['qa/inputs.json']=(r/'work/inputs.json').read_text()
sources['qa/release-sha256.txt']=(r/'work/release.txt').read_text()
sources['qa/managed-input-checks.txt']=(r/'work/research-verification.txt').read_text()
sources['qa/reported-case.txt']='1872d1c3011c9495350c6d09195a002f94cc220bf8f351a5e14e039ef8cc6f31 -> d6e0aa750987ff23a2599ca7e3b1e2acd2d55966be37706e80036d7a8052ea9b\n4.8.6 + historical three-ship installer (without 4.8.8).\n'
(r/'work/git.json').write_text(json.dumps(sources,ensure_ascii=True,separators=(',',':')))
print(len(sources),(r/'work/git.json').stat().st_size)
