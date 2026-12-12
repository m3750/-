"""Build the Korean display bindings for the reviewed DCM 1.0.5 assembly."""
import base64
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

PORTS = {
    "your fleet's nearest port: ": "소속 함대에서 가장 가까운 항구: ",
    "your fleet's main base: ": "소속 함대의 주 항구: ",
    "your fleet's main airfield: ": "소속 함대의 주 비행장: ",
    "your airfield: ": "소속 비행장: ",
    "the nearest friendly airfield: ": "가장 가까운 아군 비행장: ",
    "the nearest friendly port: ": "가장 가까운 아군 항구: ",
}


def pair(node):
    return tuple(base64.b64decode(node.attrib[k]).decode() for k in ("source64", "target64"))


def build(dictionary, inventory, output):
    root = ET.parse(dictionary).getroot()
    old_methods = defaultdict(dict)
    vocabulary = defaultdict(Counter)
    for block in root:
        for node in block:
            if "source64" not in node.attrib:
                continue
            source, target = pair(node)
            vocabulary[source][target] += 1
            if block.tag == "method":
                old_methods[block.attrib["context"].split("|")[0]][source] = target

    native = defaultdict(set)
    for line in inventory.read_text(encoding="utf-8-sig").splitlines():
        if line.count("\t") >= 2:
            typ, method, value = line.split("\t", 2)
            native[typ + "::" + method].add(value)
    rows = {}

    def lookup(source):
        if not vocabulary[source]:
            raise ValueError(f"No reviewed translation for {source!r}")
        return vocabulary[source].most_common(1)[0][0]

    def add(method, selected=None, extra=None):
        qualified, = [key for key in native if key.endswith("." + method)]
        previous = old_methods[qualified]
        rules = previous.copy() if selected is None else {
            source: previous.get(source) or lookup(source) for source in selected
        }
        rules.update(extra or {})
        for source, target in rules.items():
            if source not in native[qualified]:
                if selected is not None or source in (extra or {}):
                    raise ValueError(f"{qualified} is missing the reviewed literal {source!r}")
                continue
            if source != target:
                # Date formatting may differ. Parameter identity and multiplicity must match.
                slots = r"\{(\d+)(?:[^}]*)\}"
                if sorted(re.findall(slots, source)) != sorted(re.findall(slots, target)):
                    raise ValueError(f"Format argument mismatch in {qualified}: {source!r}")
                rows[qualified, source] = target

    add("StartScreenViewModel::.ctor", extra={"fleet": lookup("Fleet")})
    add("StartScreenViewModel::get_ModVersion", ["Dynamic Campaign Mod v1.0.5"])
    for method in ["BuildAskDetail", "FillAskRow", "ShipLines", "MarkSelected", ".ctor"]:
        add("ProcurementViewModel::" + method)
    for method in ["BuildAskCatalogue", "BuildCatalogue"]:
        add("ProcurementViewModel::" + method, [" opens the first"])
    add("ProcurementViewModel::get_Header", ["Shipyard"])
    add("ProcurementViewModel::get_BuildHead", ["ARRIVES"])
    add("ProcurementViewModel::BuildDetail", ["IN SERVICE"])
    add("StrategyViewModel::WindowModel", ["Shipyard"])
    add("TopBarViewModel::Labels")
    add("TopBarViewModel::Plate", ["next: ", "next ", "next"])
    add("TopBarView::DayTitle")
    add("FrontCorps::TopBarBox", ["{0} fronts", "1 front", "holding", "{0} attacks", "1 attack", "on our line", "ours"])
    add("Admiralty::BarredReason", ["Asked for from "])
    add("Admiralty::ArrivesAt", [], PORTS)

    for group in ["category", "rank", "screen226_ranks"]:
        for node in root.find(f"map[@name='{group}']"):
            source, target = pair(node)
            if source != target:
                rows.setdefault(("word", source), target)
    for source in ["Easy", "Normal", "Hard", "RDML", "ADM"]:
        rows.setdefault(("word", source), lookup(source))

    def encode(value):
        return base64.b64encode(value.encode()).decode("ascii")

    with output.open("w", encoding="utf-8", newline="\n") as dst:
        for (key, source), target in sorted(rows.items()):
            dst.write(f"{key}\t{encode(source)}\t{encode(target)}\n")
    print("Display rules:", sum(key != "word" for key, _ in rows))


if __name__ == "__main__":
    build(*(Path(arg) for arg in sys.argv[1:]))
