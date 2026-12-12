"""Verify the embedded resources after extracting both UI105 assemblies using Mono.Cecil."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
from pathlib import Path


def verify(old, new, inputs, dll, base):
    original = (old / "bindings.tsv").read_bytes()
    merged = (new / "bindings.tsv").read_bytes()
    filenames = ["bindings_additions_2219.tsv", "bindings_additions_revival.tsv",
                 "bindings_word_additions.tsv", "bindings_decisions.tsv"]
    chunks = [original] + [(inputs / name).read_bytes() for name in filenames]
    assert [len(chunk.splitlines()) for chunk in chunks] == [266, 27, 112, 34, 1]
    assert merged == b"".join(chunks)
    rules = [line.split(b"\t") for line in merged.splitlines()]
    assert len(rules) == len({(r[0], base64.b64decode(r[1])) for r in rules}) == 440
    assert all(len(r) == 3 for r in rules)
    for _, src, dst in rules:
        for value in [src, dst]:
            base64.b64decode(value, validate=True).decode("utf-8")
    catalog = (new / "catalog.tsv").read_bytes()
    assert catalog == (old / "catalog.tsv").read_bytes()
    counts = Counter(line.split(b"\t",1)[0].decode() for line in catalog.splitlines())
    assert counts == dict(asset=68, edit=1441, menu=5, intel=46, literal=28, editorbrief=1)
    story = (new / "story.tsv").read_bytes()
    assert story == (inputs / "story_additions.tsv").read_bytes()
    assert Counter(line.split(b"\t",1)[0] for line in story.splitlines()) == {b"story.opening":2,b"firstOrder.title":1}
    assert sha256(base.read_bytes()).hexdigest()=="a11705bd448b64cc3829ac7252fc5e13a72f6b00be124cbd1294e24142f0cff4"
    print("DLL", dll.stat().st_size, sha256(dll.read_bytes()).hexdigest())
    print("bindings", len(rules), "lost 0, duplicates 0, preserved exact ordering and bytes")
    print("catalog", dict(counts), sha256(catalog).hexdigest())
    print("story 3 exact, main gate identity verified")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ["old","new","inputs","dll","base"]:
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    verify(args.old,args.new,args.inputs,args.dll,args.base)
