set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
: "${DCM_BUILD_ENV:?Set DCM_BUILD_ENV to the existing Mono compiler environment script}"
: "${DCM480_HOSTS:?Set DCM480_HOSTS to the supported 4.8.0 DLL directory}"
: "${DCM480_LAYOUT:?Set DCM480_LAYOUT to the 4.8.0 research markup}"
source "$DCM_BUILD_ENV"
mkdir -p "$here/qa" "$here/built"
python "$here/src/layout.py" "$DCM480_LAYOUT" "$here/qa/new.xaml"
"${CS[@]}" -target:library -resource:"$here/pack/tools/aliases.tsv.gz",aliases.gz -resource:"$here/pack/tools/sensors.tsv.gz",sensors.gz -r:"$DEP102/0Harmony.dll" -out:"$here/qa/DCM90s.Patch482.dll" "$here/src/Fixes.cs"
"${CS[@]}" -r:"$DEP102/Mono.Cecil.dll" -out:"$here/qa/Build.exe" "$here/src/Build.cs" "$here/src/Rush.cs"
for f in "$DCM480_HOSTS"/*.dll; do
 "${MR[@]}" "$here/qa/Build.exe" "$f" "$here/built/$(basename "$f")" "$here/qa/DCM90s.Patch482.dll" "$DCM480_LAYOUT" "$here/qa/new.xaml"
done
