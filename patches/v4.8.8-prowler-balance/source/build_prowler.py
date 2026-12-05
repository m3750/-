"""Build the Korean Windows patch from the 4.8.7 distribution and this overlay."""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

OLD = 'DCM90s_4.8.7/'
NEW = 'DCM90s_4.8.8/'
OVERLAY = (
    'tools/start.py', 'tools/repair.py', 'tools/prowler.py', 'README.md',
    '사용법.txt', 'source/build_prowler.py', 'source/verify_prowler.py',
)


def build(previous, output):
    project = Path(__file__).resolve().parents[1]
    with ZipFile(previous) as old:
        names = set(old.namelist())
        for file in ('01_Install.cmd', 'tools/start.py', 'tools/repair.py', 'runtime/python.exe'):
            if OLD + file not in names:
                raise ValueError('4.8.7 배포 ZIP을 확인하세요.')
        with ZipFile(output, 'w', compression=ZIP_DEFLATED, compresslevel=5) as new:
            for name in sorted(names):
                if name.startswith(OLD) and not name.endswith('/'):
                    rel = name[len(OLD):]
                    if rel not in OVERLAY:
                        new.writestr(NEW + rel, old.read(name))
            for rel in OVERLAY:
                new.write(project / rel, NEW + rel)
    with ZipFile(output) as result:
        bad = result.testzip()
        if bad:
            raise ValueError('ZIP 무결성 검사 실패 · ' + bad)


if __name__ == '__main__':
    build(*sys.argv[1:])
