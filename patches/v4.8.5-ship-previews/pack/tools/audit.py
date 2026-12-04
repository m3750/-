"""Read-only inspection of registered and original profile lookups on the player's PC."""
import csv
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re

from repair import PROFILE_DIR, has_detail

DATA = Path(__file__).resolve().parents[1] / "Review_2229.csv"


def inspect(mod, output):
    with DATA.open(encoding="utf-8-sig", newline="") as file:
        catalogue = {row["등록 ID"]: row for row in csv.DictReader(file)}
    with (mod / "dcm90_registry.tsv").open(encoding="utf-8-sig", newline="") as file:
        ids = dict.fromkeys(row[0] for row in csv.reader(file, delimiter="\t") if len(row) == 10)
    verdicts = {}

    @lru_cache(None)
    def check(path):
        try:
            if not path.is_file():
                return "외부 PNG 없음"
            if path.stat().st_size > 32 * 1024 * 1024:
                return "대형 파일 · 수동 확인"
            data = path.read_bytes()
            key = sha256(data).digest()
            if key not in verdicts:
                verdicts[key] = "그림 있음" if has_detail(data) else "회색 생성물·단색·손상 의심"
            return verdicts[key]
        except (ValueError, OSError) as error:
            return "검사 보류 · " + str(error)

    def status(folder, key):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", key or ""):
            return "조회 키 확인 필요"
        return check(folder / PROFILE_DIR / (key + ".png"))

    folder = mod.parent / "original"
    with output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["등록 ID", "표시 이름", "원본 ID", "로컬 모드 등록 ID", "로컬 모드 원본 ID",
                         "기본 게임 원본 ID", "실게임 확인 사항"])
        for index, key in enumerate(ids, 1):
            row = catalogue.get(key, {})
            raw = row.get("원본 ID", "")
            results = [status(mod, key), status(mod, raw), status(folder, raw)]
            if any("의심" in r for r in results):
                note = "조선소 목록·상세창과 도감의 표시를 대조"
            elif "그림 있음" in results:
                note = "이미지 파일 확인 · 게임 표시 및 형식 일치 여부 별도"
            else:
                note = "게임 내장 그림 또는 다른 모드의 표시를 확인"
            writer.writerow([key, row.get("표시 이름", ""), raw, *results, note])
            if index % 100 == 0:
                print(f"{index:,} / {len(ids):,}", flush=True)
    return len(ids)
