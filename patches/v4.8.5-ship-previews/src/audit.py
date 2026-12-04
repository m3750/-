"""Compare known campaign registrations, prior PC audit and actual distribution PNGs."""
import collections
import csv
import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
pack = root / "preview485/pack"
assets = json.loads(gzip.decompress((root / "delivery482/pack/tools/assets.json.gz").read_bytes()))
with (root / "upload/Preview_Audit.csv").open(encoding="utf-8-sig", newline="") as file:
    previous = {r["등록 ID"]: r for r in csv.DictReader(file)}
def rows(file):
    with (root / file).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, delimiter="\t"))
titles = dict(rows("fleetfix/titles.tsv")); titles.update(rows("release475/titles.tsv"))
reviewed = {r["alias"]:r["art_file"] for r in json.loads((pack/"tools/variants.json").read_bytes())}
reviewed.update(d9_review_053_brs_usn_ssbn_alabama="ohio_ssbn.png",
                d9_review_856_usn_cg_bunker_hill_vls_2024_late="bunker_hill_2024.png")

@lru_cache(None)
def inspect(digest):
    if not digest:
        return "배포 PNG 미수록"
    path = root / "release475/pack/tools/art" / digest
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with Image.open(path) as img:
        img.verify()
    with Image.open(path) as img:
        data = np.asarray(img.convert("RGBA"))
        rgb = data[:, :, :3][data[:, :, 3] >= 16]
        if len(rgb) < 16 or not (rgb != rgb[0]).any():
            return "단색·빈 그림 확인 필요"
        if img.width == 640 and img.height <= 220:
            opaque = data[:, :, :3][data[:, :, 3] >= 245].astype(np.int16)
            if len(opaque) > 30 and ((abs(opaque[:,1]-opaque[:,0]-8) <= 2) &
                    (abs(opaque[:,2]-opaque[:,1]-9) <= 2)).mean() > .92:
                return "기존 생성기 회색 선체 확인 필요"
    return "배포 PNG 픽셀 확인"

counts, sources = collections.Counter(), collections.Counter()
with (pack/"Review_2229.csv").open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["등록 ID","원본 ID","표시 이름","국가","구분","도입연도","직전 PC 점검 기록","직전 선택 파일",
                     "기존 배포 그림 판독","이번 패치 대표 그림","창작마당 전용 후보 수"])
    for r in rows("release475/test_registry.tsv"):
        alias, country, kind, year = r[:4]
        raw, digest, candidates = assets[alias][:3]
        record = previous.get(alias, {})
        pc = record.get("미리보기 출처","직전 기록 없음")
        result = inspect(digest)
        counts[result] += 1
        sources[pc] += 1
        writer.writerow([alias,raw,titles.get(alias,titles.get(raw,"")),country,kind,year,pc,record.get("선택 파일",""),
                         result,reviewed.get(alias,""),len(candidates)])
print("배포", counts, "이전 PC", sources, "등록", sum(counts.values()), "고유 PNG", inspect.cache_info().misses-1)
