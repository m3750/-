"""Pack the comparison tool, a previous user inventory and the embedded runtime."""
import csv
import gzip
import io
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build(scan, runtime, output):
    home = Path(__file__).resolve().parents[1]
    with ZipFile(scan) as archive, archive.open('파일목록.csv') as src:
        data = io.StringIO(newline='')
        writer = csv.writer(data)
        for r in csv.DictReader(io.TextIOWrapper(src, encoding='utf-8-sig')):
            writer.writerow([r[k] for k in ('라이브러리', '창작마당 ID', '모드 내 경로', '바이트', '텍스트 SHA256')])
    with ZipFile(output, 'w', compression=ZIP_DEFLATED, compresslevel=5) as dst:
        dst.writestr('tools/previous.csv.gz', gzip.compress(data.getvalue().encode(), mtime=0))
        for f in ('tools/collect.py','tools/steam_paths.py','사용법.txt','01_Collect.cmd'):
            dst.write(home / f, f)
        with ZipFile(runtime) as src:
            for n in src.namelist():
                if '/runtime/' in n and not n.endswith('/'):
                    dst.writestr('runtime/' + n.split('/runtime/', 1)[1], src.read(n))
    with ZipFile(output) as z:
        assert z.testzip() is None and 'runtime/python.exe' in z.namelist()


if __name__ == '__main__':
    build(*sys.argv[1:])
