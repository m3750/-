"""Select existing 90s distribution art for screenshot-confirmed targets."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

base = Path(__file__).resolve().parents[2]
dest = base / "preview485/pack/tools"
assets = json.loads(gzip.decompress((base / "delivery482/pack/tools/assets.json.gz").read_bytes()))
titles = dict(csv.reader((base / "release475/titles.tsv").open(encoding="utf-8"), delimiter="\t"))
targets = [
    ("d9_review_979_usn_ddg_burke_f2a_081_early", "d9_review_920_usn_ddg_arleigh_burke_flight2a_2000", "burke_iia_2000"),
    ("d9_review_983_usn_ddg_burke_f2a_085_early", "d9_review_920_usn_ddg_arleigh_burke_flight2a_2000", "burke_iia_2000"),
    ("d9_review_990_usn_ddg_burke_f2a_091_early", "d9_review_989_usn_ddg_burke_f2a_091", "ddg_91"),
    ("d9_review_994_usn_ddg_burke_f2a_097_early", "d9_review_993_usn_ddg_burke_f2a_097", "ddg_97"),
    ("d9_review_998_usn_ddg_burke_f2a_099_early", "d9_review_997_usn_ddg_burke_f2a_099", "ddg_99"),
    ("d9_review_2096_usn_fa-18e_early", "d9_review_2096_usn_fa-18e", "fa18e"),
    ("d9_review_2098_usn_fa-18f_early", "d9_review_2098_usn_fa-18f", "fa18f"),
    ("d9_review_2097_usn_fa-18e_blk3", "d9_review_2096_usn_fa-18e", "fa18e"),
]
rows = []
for alias, donor, stem in targets:
    raw, fingerprint, files = assets[donor][:3]
    data = (base / "release475/pack/tools/art" / fingerprint).read_bytes()
    assert hashlib.sha256(data).hexdigest() == fingerprint
    (dest / "profiles" / (stem + ".png")).write_bytes(data)
    rows.append(dict(title=titles[alias], raw=assets[alias][0], alias=alias,
                     workshop_id="3737267013" if "_fa-18" in alias else "3390330875",
                     art_file=stem + ".png", art_hash=fingerprint))
(dest / "variants.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
