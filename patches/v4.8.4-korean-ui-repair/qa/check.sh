#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
qa="$root/qa"
work="$root/work"
: "${DCM_BUILD_ENV:?Mono compiler environment}" "${DCM104_DLL:?DCM 1.0.4 DLL}" "${DCM216_ZIP:?DCM Korean 2.2.16 ZIP}"
source "$DCM_BUILD_ENV"
python3 - "$work" <<'PY'
import base64,json,sys
from pathlib import Path
p=Path(sys.argv[1])
rows=json.loads((p/'applied.json').read_bytes())
(p/'test-rules.tsv').write_text(''.join('\t'.join(base64.b64encode(v.encode()).decode() for v in row)+'\n' for row in rows))
PY
"${CS[@]}" -r:"$DEP102/0Harmony.dll" -out:"$work/LanguageTest.exe" "$qa/LanguageTest.cs"
"${MR[@]}" "$work/LanguageTest.exe" "$DCM104_DLL" "$work/built/SONSSAM_DCM_Korean.dll" "$work/test-rules.tsv"
"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$work/Extract.exe" "$qa/Extract.cs"
"${CS[@]}" -out:"$work/NestedTest.exe" "$qa/NestedTest.cs"
mkdir -p "$work/qa_modules"
for host in "$work/built/"*.dll; do
    [[ $host == *SONSSAM* ]] && continue
    "${MR[@]}" "$work/Extract.exe" "$host" "$work/qa_modules"
    "${MR[@]}" "$work/NestedTest.exe" "$work/qa_modules/InitProjects.dll" "$work/qa_modules/InstallFleet.dll"
done
python3 -B "$qa/test_install.py" "$DCM216_ZIP" "$DCM483_KOREAN"

"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$work/BranchTest.exe" "$qa/BranchTest.cs"
"${MR[@]}" "$work/BranchTest.exe" "$work/before/SONSSAM_DCM_Korean.dll" "$work/built/SONSSAM_DCM_Korean.dll"
"${CS[@]}" -r:"$DEP102/0Harmony.dll" -out:"$work/ShopProbe.exe" "$qa/ShopProbe.cs"
"${CS[@]}" -r:"$DEP102/0Harmony.dll" -r:"$FX102/System.Xml.dll" -out:"$work/WindowProbe.exe" "$qa/WindowProbe.cs"
for variant in before built; do
    language="$work/$variant/SONSSAM_DCM_Korean.dll"
    "${MR[@]}" "$work/ShopProbe.exe" "$DCM104_DLL" "$language" hook
    "${MR[@]}" "$work/WindowProbe.exe" "$DCM104_DLL" "$language" "$work/windows-$variant"
done
python3 "$qa/window_compare.py" "$work/windows-before" "$work/windows-built"
