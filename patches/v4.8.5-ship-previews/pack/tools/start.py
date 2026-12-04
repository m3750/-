import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from locations import select
from repair import sha, assemble
from transaction import run


def main():
    mode = sys.argv[1]
    legal = {"check", "apply", "undo", "audit", "korean-apply", "korean-undo", "korean-check"}
    if mode not in legal:
        raise ValueError("지원하지 않는 실행 방식입니다.")
    mod = select(sys.argv[2] if len(sys.argv) > 2 else None)
    print("로컬 모드 경로", mod)
    if mode == "audit":
        from audit import inspect
        from datetime import datetime
        output = Path(__file__).resolve().parents[1] / datetime.now().strftime("My_Preview_Audit_%Y%m%d_%H%M%S_%f.csv")
        print(f"등록 {inspect(mod, output):,}건 점검 · {output}")
        return
    root, folder, planner = mod, "ShipPreviews485", assemble
    if mode.startswith("korean-"):
        from korean import plan
        root, folder, planner = mod.parent, "KoreanClasses485", plan
        mode = mode.removeprefix("korean-")
    state = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DCM90s" / folder / sha(str(root).casefold().encode())[:18]
    for line in run(mode, root, state, planner):
        print(line)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, EOFError, KeyError) as error:
        print("중단 ·", error)
        sys.exit(1)
