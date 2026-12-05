"""Exercise the packaged collector against a miniature Workshop tree."""
import csv
import gzip
import io
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile


def verify(package):
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        output = home / 'out'
        workshop = home / 'steamapps/workshop/content/1286220'
        with ZipFile(package) as pkg:
            for name in ('tools/collect.py', 'tools/steam_paths.py', 'tools/previous.csv.gz'):
                pkg.extract(name, home)
        with gzip.open(home / 'tools/previous.csv.gz', 'rt', encoding='utf8', newline='') as f:
            baseline = list(csv.reader(f))
        assert len(baseline) == 80355
        original = next(row for row in baseline if row[4] and row[2].endswith('.ini'))
        config = workshop / original[1] / original[2]
        config.parent.mkdir(parents=True)
        config.write_bytes(b'[Test]\nChanged=1')
        for wid in ('3844572609','3689494996','3606718549'):
            donor = workshop / wid / 'vessels/fixture.ini'
            donor.parent.mkdir(parents=True)
            donor.write_bytes(b'[Fixture]\n')
            (donor.parent.parent / 'module.exe').write_bytes(b'not-to-copy')
        result = subprocess.run([sys.executable, '-B', str(home / 'tools/collect.py'), str(workshop), '--out', str(output)], text=True, capture_output=True, check=True)
        assert '3/3' in result.stdout
        with ZipFile(next(output.glob('*.zip'))) as z:
            assert z.testzip() is None
            assert len([p for p in z.namelist() if p.startswith('원본/')]) == 3
            assert not any(p.endswith('.exe') for p in z.namelist())
            diff = list(csv.reader(io.TextIOWrapper(z.open('기존구독_변경.csv'), encoding='utf-8-sig')))
            assert any(r[1:4] == [original[1], '내용 변경', original[2]] for r in diff)
            assert len([r for r in diff if r[2] == '새 구독 폴더']) == 3
        assert config.read_bytes() == b'[Test]\nChanged=1'
        print('PASS · three folders, previous SHA comparison, read-only inputs, ZIP integrity')


if __name__ == '__main__':
    verify(sys.argv[1])
