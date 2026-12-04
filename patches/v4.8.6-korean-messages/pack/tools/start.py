import os
import sys
from pathlib import Path

from locations import select
from repair import sha, combined
from transaction import run

def main():
    mode = sys.argv[1]
    if mode not in {"check", "apply", "undo"}:
        raise ValueError("지원하지 않는 실행 방식입니다.")
    root = select(sys.argv[2] if len(sys.argv) > 2 else None)
    print("DCM 한글패치 폴더", root)
    identity = sha(str(root).casefold().encode())[:18]
    state = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DCM90s" / "MessageKorean486" / identity
    for line in run(mode, root.parent, state, lambda assets: combined(assets, root)):
        print(line)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, KeyError) as error:
        print("중단 ·", error)
        sys.exit(1)
