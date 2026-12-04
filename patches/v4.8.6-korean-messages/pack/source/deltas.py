"""Build the supported byte deltas from the final assembly and known overlay DLLs."""
import hashlib
import json
import sys
from pathlib import Path
from make_delta import encode

def generate(tools, target, inputs):
    output = target.read_bytes()
    delta_dir = tools / "delta"
    delta_dir.mkdir(exist_ok=True, parents=True)
    builds = {"output": hashlib.sha256(output).hexdigest(), "inputs": []}
    for path in inputs:
        original = path.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        builds["inputs"].append(digest)
        (delta_dir / (digest + ".dz")).write_bytes(encode(original, output))
    (tools / "builds.json").write_text(json.dumps(builds, indent=2) + "\n")

if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]), list(map(Path, sys.argv[3:])))
