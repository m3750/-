"""Restore beta03 package contents from the unmodified cumulative beta02 installer directory."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
from zipfile import ZipFile
import tempfile

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rebuild(base, dest):
    archive = Path(__file__).with_name("delta.zip")
    if dest.exists():
        raise SystemExit("출력 폴더가 이미 존재합니다.")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp) / "package"
        shutil.copytree(base, work, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        with ZipFile(archive) as z:
            z.extractall(tmp)
        shutil.copytree(Path(tmp) / "overlay", work, dirs_exist_ok=True)
        beta = work / "tools/beta03"
        target = beta / "hosts"
        target.mkdir(exist_ok=True)
        for key, final in json.loads((beta/"host-map.json").read_bytes()).items():
            name = key + ".dll"
            seed = work/"tools/hosts"/name
            if sha(seed) != key:
                raise ValueError("기준 DLL 지문이 다릅니다. " + key)
            shutil.copy2(seed, target/name)
            subprocess.run(["git", "apply", "--binary", str(Path(tmp)/"patches"/(key+".patch"))], cwd=target, check=True)
            if sha(target/name) != final:
                raise ValueError("수정 DLL 지문이 다릅니다. " + key)
        expected = json.loads((Path(tmp)/"manifest.json").read_bytes())
        actual = {f.relative_to(work).as_posix():sha(f) for f in work.rglob("*") if f.is_file()}
        if expected != actual:
            raise ValueError("누적 설치 파일 목록 또는 지문이 다릅니다.")
        work.rename(dest)

if __name__ == "__main__":
    rebuild(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
