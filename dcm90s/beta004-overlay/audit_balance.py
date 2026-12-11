"""Audit the supplied 0.04 CSVs without editing game data (Python 3, standard library)."""
import argparse
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def indexed(rows, key):
    by_id = {row[key]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return by_id


def audit(inputs, output):
    draft = indexed(read_rows(inputs / "balance_draft.csv"), "unit_id")
    built = indexed(read_rows(inputs / "real_built.csv"), "unit_id")
    if draft.keys() != built.keys():
        raise ValueError("Production table IDs differ")
    majors = {"US", "China", "Soviet"}
    stats = Counter()
    for year in ("1972", "1985"):
        actual = indexed(read_rows(inputs / f"prices_{year}.csv"), "key")
        if draft.keys() != {key for key, row in actual.items() if row["nation"] not in majors}:
            raise ValueError(f"Country scope differs for {year}")
        suffix = "" if year == "1972" else "1985"
        for key, row in draft.items():
            source = actual[key]
            price = int(source["price" + year])
            raw = row["cur_research_price" if not suffix else "price1985"]
            if (price != int(raw) or source["nation"] != row["nation"]
                    or source["kind"] != row["kind"] or source["cap"] != row["cur_cap"]):
                raise ValueError(f"{year} {key}: base data differ")
            proposed = round(Fraction(4 * price, 5)) if price > 0 else price
            if int(row["prop_research_price" + suffix]) != proposed:
                raise ValueError(f"{year} {key}: discount mismatch")
            # The CSV was generated using binary floating-point round for the second stage.
            for level, factor in (("easy", 0.85), ("normal", 1), ("hard", 1.15)):
                expected = round(proposed * factor) if proposed > 0 else proposed
                if int(row[f"prop_{level}{suffix}"]) != expected:
                    raise ValueError(f"{year} {key}: difficulty mismatch")
            stats[(year, "negative" if price < 0 else "zero" if price == 0 else "positive")] += 1
    fields = ["unit_id", "nation", "kind", "class_name", "cur_cap", "prop_cap_before_real",
              "prop_cap", "real_built", "planned", "real_built_source", "delta_vs_game",
              "delta_vs_old_draft", "review"]
    with output.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for key, row in draft.items():
            if row["prop_cap"] != built[key]["prop_cap_new"]:
                raise ValueError(f"{key}: cap tables differ")
            delta = int(row["prop_cap"]) - int(row["cur_cap"])
            old_delta = int(row["prop_cap"]) - int(row["prop_cap_before_real"])
            if row["kind"] == "air":
                note = "항공기 생산 수량 조사 제외 · 현행 유지"
            elif not row["real_built_source"] or not row["real_built"]:
                note = "확인 필요 · 근거 부족, 현행 유지"
            elif row["planned"]:
                note = "확인 필요 · 계획과 실제 인도 수량 분리"
            elif delta:
                note = "확인 필요 · 해당국·연도·변형 공유 상한 및 WB 실효 확인"
            else:
                note = "제안값이 현행과 같음"
            writer.writerow({**{k: row[k] for k in fields if k in row},
                             "delta_vs_game": delta, "delta_vs_old_draft": old_delta, "review": note})
            stats[("cap", row["kind"], (delta > 0) - (delta < 0))] += 1
    print(f"{len(draft)} rows / {len({r['nation'] for r in draft.values()})} nations")
    for key, value in sorted(stats.items()):
        print(*key, value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("output_csv", type=Path)
    args = parser.parse_args()
    audit(args.input_dir, args.output_csv)
