"""Rebuild the UI105 binding resource from the released rows and the Muse handoff."""
import argparse
import base64
from pathlib import Path

ADDITIONS = [
    ("bindings_additions_2219.tsv", 27),
    ("bindings_additions_revival.tsv", 112),
    ("bindings_word_additions.tsv", 34),
    ("bindings_decisions.tsv", 1),
]


def merge(base, additions, destination):
    seen = set()
    chunks = []
    for path, expected in [(base, 266)] + [(additions / name, n) for name, n in ADDITIONS]:
        data = path.read_bytes()
        rows = data.decode("utf-8").splitlines()
        if len(rows) != expected or not data.endswith(b"\n"):
            raise ValueError(f"Unexpected layout: {path}")
        for row in rows:
            method, source, target = row.split("\t")
            key = (method, base64.b64decode(source, validate=True).decode("utf-8"))
            base64.b64decode(target, validate=True).decode("utf-8")
            if key in seen:
                raise ValueError(f"Duplicate rule: {key}")
            seen.add(key)
        chunks.append(data)
    destination.write_bytes(b"".join(chunks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["base", "additions", "destination"]:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    merge(args.base, args.additions, args.destination)
