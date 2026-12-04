"""Build and verify a portable v4.8.5 Windows archive from the staged installer."""
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

def package(source, output):
    files = [p for p in sorted(source.rglob('*')) if p.is_file()
             and '__pycache__' not in p.parts and p.name != 'Preview_Audit.csv' and p.suffix != '.pyc']
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
        for path in files:
            info = ZipInfo('DCM90s_v4.8.5/' + path.relative_to(source).as_posix(), (2026, 12, 5, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        for file, info in zip(files, archive.infolist(), strict=True):
            assert file.read_bytes() == archive.read(info)
    print(f'{output.name}: {len(files)} verified files, {output.stat().st_size:,} bytes')

if __name__ == '__main__':
    package(Path(sys.argv[1]), Path(sys.argv[2]))
