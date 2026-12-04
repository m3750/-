"""Repair the carrier's actual aircraft key in the local mod language and aircraft tables."""
from pathlib import Path
from profile import has_detail
from locale_ini import decode, layout, patch
from locations import steam

AIR = "usn_sh-3j"
SOURCE = Path(__file__).resolve().parent / "air"
LABELS = {
    "Type": ("ASW Helicopter", "대잠 헬기"),
    "Default": ("SH-3J Sea King,SH-3J", "SH-3J 시 킹,SH-3J"),
    "DefaultDescription": (
        "The SH-3J Sea King is the embarked helicopter in this mod configuration.",
        "이 모드에서 함상 항공대로 운용하는 SH-3J 시 킹 대잠 헬기입니다."),
    "Squadron1": ("SH-3J HS-9 'Sea Griffins',SH-3J", "SH-3J 제9대잠헬기비행대 ‘시 그리핀스’,SH-3J"),
    "Callsigns": ("Default,Griffin|Squadron1,Griffin", "Default,Griffin|Squadron1,Griffin"),
}

def readable_image(path):
    return path.is_file() and 48 <= path.stat().st_size <= 10_000_000 and has_detail(path.read_bytes())

def plan(mod, put):
    notes = []
    for lang, index in (("language_ko", 1), ("language_en", 0)):
        path = mod / lang / "aircraft_names.ini"
        raw = path.read_bytes() if path.is_file() else b""
        edits = [(AIR, key, {"", text[0], "Missing Type"} if key!="DefaultDescription" else {""}, text[index])
                 for key, text in LABELS.items()]
        updated, _, _ = patch(raw, edits)
        put(path, updated)
    # Only use stock/provider configs when the mod does not already supply its own.
    workshop = [p / "workshop" / "content" / "1286220" / "3413868677"
                for p in dict.fromkeys([p for p in mod.parents if p.name.casefold()=="steamapps"] +
                                       [p / "steamapps" for p in steam()])]
    for name in (AIR + ".ini", AIR + "_squadrons.ini"):
        dest = mod / "aircraft" / name
        supplied = SOURCE / name
        origin = next((p/"aircraft"/name for p in workshop if (p/"aircraft"/name).is_file()), supplied)
        raw = dest.read_bytes() if dest.is_file() else origin.read_bytes()
        if name.endswith("_squadrons.ini") and raw == supplied.read_bytes():
            # Provider lists three squadrons but defines only [Squadron1] and [Default].
            raw, _, _ = patch(raw, [("General","NumberOfSquadrons",{"3"},"1")])
        put(dest, raw)
    dest = mod / "ui/profiles" / (AIR + ".png")
    family = SOURCE/"sea_king_family.png"
    if not readable_image(dest) or dest.read_bytes() == family.read_bytes():
        options = [p/"ui/profiles"/(AIR+".png") for p in workshop]
        options += [p/"ui/profiles/usn_sh-3h.png" for p in (mod, mod.parent/"original", *workshop)]
        options += [family]
        source = next(p for p in options if readable_image(p))
        put(dest, source.read_bytes())
        notes.append("SH-3J 미리보기 · " + source.name)
    return notes
