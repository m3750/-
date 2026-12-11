"""Package the verified Windows HF1 update and the cumulative distribution."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

def digest(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()

def build(root, old03, old04, out):
    manifest = json.loads((root/'package_hashes.json').read_text(encoding='utf8'))
    assert len(list((root/'payload').glob('*.dll'))) == 6
    sources = {}
    for path in (old03, old04):
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
        with path.open('rb') as stream:
            sources['Legacy/' + path.name] = digest(stream)
    out.mkdir(exist_ok=True, parents=True)
    for edition in ('Update', 'Cumulative'):
        path = out/f'DCM90s_Beta004_DCM105_HF1_{edition}.zip'
        staging = path.with_suffix('.building')
        try:
            with zipfile.ZipFile(staging,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
                for member in sorted(root.rglob('*')):
                    if member.is_file() and '__pycache__' not in member.parts:
                        archive.write(member,member.relative_to(root))
                if edition == 'Cumulative':
                    for old in (old03,old04):
                        archive.write(old,'Legacy/'+old.name,compress_type=zipfile.ZIP_STORED)
            with zipfile.ZipFile(staging) as archive:
                assert archive.testzip() is None
                assert len(archive.namelist()) == len(set(archive.namelist()))
                checks = dict(manifest)
                if edition == 'Cumulative':
                    checks.update(sources)
                for name, required in checks.items():
                    with archive.open(name) as stream:
                        assert digest(stream) == required, name
            staging.replace(path)
        finally:
            staging.unlink(missing_ok=True)
        print(path.name, path.stat().st_size)

if __name__ == '__main__':
    build(*(Path(arg) for arg in sys.argv[1:]))
