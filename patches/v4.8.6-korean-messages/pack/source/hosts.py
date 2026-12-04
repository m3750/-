"""Produce one checked host delta per supported DCM90s installation."""
from pathlib import Path
import hashlib
import json
import sys
from make_delta import encode

old, new, tools = map(Path, sys.argv[1:])
builds = {}
for target in sorted(new.glob("*.dll")):
    original = (old / target.name).read_bytes()
    updated = target.read_bytes()
    before = hashlib.sha256(original).hexdigest()
    builds[before] = hashlib.sha256(updated).hexdigest()
    (tools / "delta" / (before + ".dz")).write_bytes(encode(original, updated))
(tools / "hosts.json").write_text(json.dumps(builds, indent=2) + "\n")
