"""Repair verified ship and aircraft profile lookups using original and campaign IDs."""
import csv
import hashlib
import json
import struct
import zlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import png
from locations import steam

ART = Path(__file__).resolve().parent / "profiles"
PROFILE_DIR = Path("ui/profiles")


@dataclass(frozen=True)
class Unit:
    title: str
    raw: str
    alias: str
    workshop_id: str
    art_file: str
    art_hash: str


UNITS = (
    Unit("오하이오급 (앨라배마)", "brs_usn_ssbn_alabama",
         "d9_review_053_brs_usn_ssbn_alabama", "3842027238", "ohio_ssbn.png",
         "596042e77f9a6db6f1aa8b8e6cef7e5681d3f0a7133fdf0facbe92a59acab89f"),
    Unit("타이콘데로가급 (벙커 힐·2024년 후기형)", "usn_cg_bunker_hill_vls_2024_late",
         "d9_review_856_usn_cg_bunker_hill_vls_2024_late", "3390330875", "bunker_hill_2024.png",
         "910c3140779c1eb5d3c3499722d698b13651db9d62af79c88c9bf56ac96d4069"),
)


VARIANTS = tuple(Unit(**row) for row in json.loads((ART.parent / "variants.json").read_bytes()))


def sha(data):
    if isinstance(data, Path):
        with data.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    return hashlib.sha256(data).hexdigest()


def has_detail(data):
    # profile_mesh.draw uses a 640 x <=220 RGBA image and a specific blue-grey
    # palette. Real models can be grey too, so match the generator's palette.
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[-12:] != b"\0\0\0\0IEND\xaeB\x60\x82":
        return False
    try:
        reader = png.Reader(bytes=data)
        reader.preamble()
        if reader.width * reader.height > 16_777_216:
            raise ValueError("대형 전용 이미지는 그대로 보존합니다. 크기를 확인하세요.")
        width, height, rows, _ = reader.asRGBA8()
        mesh_size = width == 640 and height <= 220
        visible = opaque = mesh = count = 0
        first = None
        varied = False
        for row in rows:
            count += 1
            if len(row) != 4 * width:
                return False
            pixels = iter(row)
            for r, g, b, a in zip(pixels, pixels, pixels, pixels):
                if a < 16:
                    continue
                visible += 1
                if first is None:
                    first = (r, g, b)
                elif first != (r, g, b):
                    varied = True
                if mesh_size and a >= 245:
                    opaque += 1
                    if abs(g - r - 8) <= 2 and abs(b - g - 9) <= 2:
                        mesh += 1
    except (png.Error, zlib.error, struct.error, IndexError, EOFError):
        return False
    return count == height and visible >= 16 and varied and not (opaque > 30 and mesh > opaque * 0.92)


def workshop_roots(mod):
    local = [p for p in mod.parents if p.name.casefold() == "steamapps"]
    libraries = local + [p / "steamapps" for p in steam()]
    return tuple(dict.fromkeys(p / "workshop/content/1286220" for p in libraries))


def assemble(mod):
    with (mod / "dcm90_registry.tsv").open(encoding="utf-8-sig", newline="") as stream:
        installed = {r[0] for r in csv.reader(stream, delimiter="\t") if len(r) == 10}
    changes, expected, notes = {}, {}, []
    workshop = workshop_roots(mod)

    @lru_cache(maxsize=None)
    def load(path):
        if not path.is_file():
            return None
        if path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError("기존 대형 파일을 보존했습니다 · " + str(path))
        return path.read_bytes()

    @lru_cache(maxsize=None)
    def detailed(path):
        data = load(path)
        return data is not None and has_detail(data)

    for unit in (*UNITS, *VARIANTS):
        if unit.alias not in installed:
            notes.append(unit.title + " · 설치된 등록표에 없음")
            continue
        relative = [PROFILE_DIR / (key + ".png") for key in dict.fromkeys((unit.raw, unit.alias))]
        destinations = [mod / rel for rel in relative]
        backup_art = (ART / unit.art_file).read_bytes()
        if sha(backup_art) != unit.art_hash:
            raise ValueError("배포 이미지 검증 실패 · " + unit.title)

        def dedicated(path):
            data = load(path)
            return data is not None and data != backup_art and detailed(path)

        folders = [mod.parent / "original", *(root / unit.workshop_id for root in workshop)]
        candidates = destinations + [folder / rel for folder in folders for rel in relative]
        source = next((path for path in candidates if dedicated(path)), None)
        art = load(source) if source else backup_art
        notes.append(unit.title + (" · 전용 그림 " + str(source) if source else " · 같은 함급·기종의 측면도 " + unit.art_file))
        for rel, dest in zip(relative, destinations):
            existing = load(dest)
            if existing == art or dedicated(dest):
                continue
            key = rel.as_posix()
            expected[key] = sha(existing) if existing is not None else None
            changes[key] = art
    return changes, notes, expected
