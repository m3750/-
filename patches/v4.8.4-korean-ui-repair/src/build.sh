#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
src="$root/src"
work="$root/work"
: "${DCM_BUILD_ENV:?Mono compiler environment script}" "${DCM104_DLL:?DCM 1.0.4 DLL}" "${DCM216_DLL:?DCM Korean 2.2.16 DLL}" "${DCM482_HOSTS:?v4.8.2 DLL directory}"
source "$DCM_BUILD_ENV"
mkdir -p "$work/before" "$work/built" "$root/pack/tools/delta"
"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$work/Catalog.exe" "$src/Catalog.cs"
"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$work/Resources.exe" "$src/Resources.cs"
"${MR[@]}" "$work/Resources.exe" "$DCM216_DLL" "$work" > "$work/resources.txt"
"${MR[@]}" "$work/Catalog.exe" "$DCM104_DLL" "$work/104.tsv"
python3 "$src/build_resources.py" "$work"
"${CS[@]}" -target:library -out:"$work/CaptionSource.dll" "$src/Captions.cs"
"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$work/Build.exe" "$src/Build.cs" "$src/Merge.cs" "$src/BranchSize.cs"
cp "$DCM216_DLL" "$work/before/SONSSAM_DCM_Korean.dll"
cp "$DCM482_HOSTS"/*.dll "$work/before/"
for f in "$work/before/"*.dll; do
    "${MR[@]}" "$work/Build.exe" "$f" "$work/built/$(basename "$f")" "$work/CaptionSource.dll" "$src/display.tsv" "$work"
done
python3 "$src/make_delta.py" "$work/before" "$work/built" "$root/pack/tools/delta"

# The first release of the joint Korean overlay has a second valid input.
python3 "$src/add_previous.py" "$DCM483_KOREAN" "$work/built/SONSSAM_DCM_Korean.dll" "$root/pack/tools"
