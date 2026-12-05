"""Assemble the Windows release from the intake ZIP and the previous embedded runtime."""
import argparse
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import shutil
from build_payload import build

HERE = Path(__file__).resolve().parent


def package(collector, runtime_kit, helper, cecil, output):
    with TemporaryDirectory() as scratch:
        root = Path(scratch)/'DCM90s_4.8.9_ThreeShips'
        tools = root/'tools'
        tools.mkdir(parents=True)
        with ZipFile(runtime_kit) as prev:
            for member in prev.namelist():
                if '/runtime/' not in member or member.endswith('/'):
                    continue
                destination = root/'runtime'/member.split('/runtime/',1)[1]
                destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_bytes(prev.read(member))
        for p in (HERE/'installer').rglob('*'):
            if p.is_file():
                destination = root/p.relative_to(HERE/'installer')
                destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,destination)
        shutil.copyfile(helper,tools/'ExtendRoster.exe')
        shutil.copyfile(cecil,tools/'Mono.Cecil.dll')
        build(collector,tools)
        with ZipFile(collector) as z:
            (root/'기존구독_변경.csv').write_bytes(z.read('기존구독_변경.csv'))
        with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=5) as z:
            for p in sorted(root.rglob('*')):
                if p.is_file():
                    z.write(p,p.relative_to(root.parent).as_posix())
        with ZipFile(output) as z:
            assert z.testzip() is None


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    for k in ('collector','runtime_kit','helper','cecil','output'):
        cli.add_argument(k,type=Path)
    a = cli.parse_args()
    package(a.collector,a.runtime_kit,a.helper,a.cecil,a.output)
