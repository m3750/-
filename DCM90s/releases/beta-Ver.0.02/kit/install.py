import hashlib
import os
import sys
import tempfile
from pathlib import Path

from locations import select

NAME = "DCM90s.BattleResultFix.dll"
EXPECTED = "7f40de15020fe88182277d40fe155675ebbd837c279add2767a71cd2361d0685"


def install(directory=None):
    source = Path(__file__).resolve().parent / "DCM_UnitUnlock_Kotlin" / NAME
    payload = source.read_bytes()
    if hashlib.sha256(payload).hexdigest() != EXPECTED:
        raise ValueError("패치 DLL이 손상됐습니다. ZIP을 다시 풀어 주세요.")
    destination = select(directory) / NAME
    if destination.is_file() and destination.read_bytes() == payload:
        print("베타 Ver.0.02 전투 결과 패치가 이미 설치되어 있습니다.", destination, sep="\n")
        return
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".tmp", delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        temp_path.write_bytes(payload)
        os.replace(temp_path, destination)
    finally:
        if temp_path.exists():
            temp_path.unlink()
    print("DCM90s 베타 Ver.0.02 전투 결과 패치 설치 완료", destination, sep="\n")


if __name__ == "__main__":
    try:
        install(sys.argv[1] if len(sys.argv) > 1 else None)
    except (OSError, ValueError, EOFError) as exc:
        print("설치 중단 ·", exc)
        sys.exit(1)
