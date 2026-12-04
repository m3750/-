"""Create a reproducible Windows ZIP from the release sources."""
from pathlib import Path
import sys
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

root=Path(__file__).resolve().parent.parent
output=Path(sys.argv[1]) if len(sys.argv)>1 else root/'DCM90s_v4.8.1_ChinaMissiles_Playtest.zip'
with ZipFile(output,'w',compression=ZIP_DEFLATED) as archive:
    for path in sorted((root/'pack').rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts or path.suffix=='.pyc':
            continue
        info=ZipInfo('DCM90s_v4.8.1/'+path.relative_to(root/'pack').as_posix(),(2026,12,4,0,0,0))
        info.compress_type=ZIP_DEFLATED
        info.create_system=3
        info.external_attr=0o100644 << 16
        archive.writestr(info,path.read_bytes())
with ZipFile(output) as archive:
    assert archive.testzip() is None
print(output.name)
