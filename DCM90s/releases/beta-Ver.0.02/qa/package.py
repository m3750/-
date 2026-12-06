"""Run from this directory or pass an explicit release directory as argv[1]."""
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
kit = root / "kit"
release = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "output"
release.mkdir(parents=True, exist_ok=True)
filename = "DCM90s.BattleResultFix.dll"
modname = "DCM_UnitUnlock_Kotlin"
digest = hashlib.sha256((kit / modname / filename).read_bytes()).hexdigest()
installer = kit / "install.py"
source, count = re.subn(r'^EXPECTED = "[a-f0-9]{64}"$', 'EXPECTED = "' + digest + '"',
                        installer.read_text(encoding="utf-8"), flags=re.MULTILINE)
assert count == 1
installer.write_text(source, encoding="utf-8")
archive = release / "DCM90s_베타_Ver.0.02_패치.zip"
members = ["01_Install.cmd", "install.py", "locations.py", "설치안내.txt", modname + "/" + filename]
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    for member in members:
        z.write(kit / member, member)

with TemporaryDirectory() as tmp, ZipFile(archive) as z:
    assert z.testzip() is None
    assert z.namelist() == members
    base = Path(tmp)
    src = base / "패치 압축 해제"
    z.extractall(src)
    game = base / "Steam 한글 경로" / "Sea Power"
    mod = game / "Sea Power_Data" / "StreamingAssets" / modname
    (mod / "vessels").mkdir(parents=True)
    registry = b"DCM90-ROSTER-1\r\n"
    (mod / "dcm90_registry.tsv").write_bytes(registry)
    (mod / "SeaPower.UnitUnlock.dll").write_bytes(b"base")

    def run(directory, expected):
        cmd = [sys.executable, "-B", str(src / "install.py"), str(directory)]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        assert result.returncode == expected, (result.stdout, result.stderr)
        return result.stdout

    # Check clean install, idempotent reinstall and replacing the previous add-on.
    assert "Ver.0.02" in run(game, 0)
    assert "이미" in run(mod, 0)
    (mod / filename).write_bytes(b"previous implementation")
    assert "설치 완료" in run(mod, 0)
    assert (mod / filename).read_bytes() == (src / modname / filename).read_bytes()
    assert "설치 중단" in run(base / "없는 경로", 1)
    (src / modname / filename).write_bytes(b"truncated download")
    assert "손상" in run(game, 1)
    assert hashlib.sha256((mod / filename).read_bytes()).hexdigest() == digest
    assert (mod / "dcm90_registry.tsv").read_bytes() == registry
    assert (mod / "SeaPower.UnitUnlock.dll").read_bytes() == b"base"
    assert {p.name for p in mod.iterdir()} == {"vessels", "SeaPower.UnitUnlock.dll", "dcm90_registry.tsv", filename}
print("PASS: ZIP integrity, fresh install, repeat install, upgrade, wrong path, corrupted payload and original files.")
print(archive, hashlib.sha256(archive.read_bytes()).hexdigest())
