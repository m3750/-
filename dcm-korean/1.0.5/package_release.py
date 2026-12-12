"""Create the translation-only distribution from a prepared release directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

BASE_HASH = "a11705bd448b64cc3829ac7252fc5e13a72f6b00be124cbd1294e24142f0cff4"
VERSION = "2.2.19"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def package(root, target):
    mod = root / "DCM한글패치"
    primary = mod / "SONSSAM_DCM_Korean.dll"
    supplement = mod / "DCMKorean.UI105.dll"
    if digest(primary) != BASE_HASH or {p.name for p in mod.rglob("*.dll")} != {primary.name, supplement.name}:
        raise ValueError("Unexpected DLL in Korean release")
    if target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Choose an output ZIP outside the input folder")

    descriptor = mod / "PCH_LOCAL_MOD.json"
    metadata = json.loads(descriptor.read_text("utf-8"))
    metadata["package_version"] = VERSION
    metadata["base_dll_sha256"] = BASE_HASH
    metadata["supplement_1_0_5"].update(version=VERSION, sha256=digest(supplement))
    write_json(descriptor, metadata)

    manifest = mod / "PACKAGE_MANIFEST.json"
    data = json.loads(manifest.read_text("utf-8"))
    data.update(version=VERSION, windows_gameplay_verified=False)
    payload = sorted(p for p in mod.rglob("*") if p.is_file())
    data["files"] = [dict(path=p.relative_to(mod).as_posix(), size=p.stat().st_size, sha256=digest(p))
                     for p in payload if p != manifest]
    write_json(manifest, data)
    write_json(root / "payload.sha256.json", {p.relative_to(mod).as_posix(): digest(p) for p in payload})
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=7) as archive:
        for p in sorted(root.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                archive.write(p, p.relative_to(root).as_posix())
    with ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise ValueError("ZIP integrity check failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("release_directory", type=Path)
    parser.add_argument("zip_path", type=Path)
    args = parser.parse_args()
    package(args.release_directory, args.zip_path)
