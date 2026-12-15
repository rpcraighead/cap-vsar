#!/usr/bin/env bash
# Build outside the checkout so the NSIS wildcard can only include staged files.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
sdk=$(realpath "${SDK:?Set SDK to the extracted X-Plane SDK}")
inputs=$(realpath "${1:?Pass the input archive directory}")
out=$(mktemp -d)
echo "Build directory $out"
cd "$out"
kit=RAP-XP12-CT206H-v1.0-RC1-Windows-x64-dual-GMA-preview.zip
(cd "$inputs" && sha256sum -c - <<SUM
9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38  py.zip
0bce5c4fd0921f99d2e858dc4d4d64193407e1b99478bc5cacecba2311abde51  pillow.zip
b6a84413deda2c473c32c4d660fae2036277c2c80342299afd8211031e55f955  $kit
SUM
)
mkdir -p pkg/{runtime,rap182,kit}
unzip -q "$inputs/py.zip" -d pkg/runtime
unzip -q "$inputs/pillow.zip" -d pkg/runtime
printf 'python313.zip\n.\n..\n' >pkg/runtime/python313._pth
for name in Observer/RAPObserver.png Observer/win_x64/RAPObserver.xpl CAP-VSAR/win_x64/RAPMission.xpl; do
    mkdir -p "pkg/kit/$(dirname "$name")"
    unzip -p "$inputs/$kit" "RAP206-Win64/$name" >"pkg/kit/$name"
done
cp "$here/setup.nsi" .
cp "$here"/{setup.py,Readme.txt} pkg/
cp "$repo/LICENSE" pkg/LICENSE.txt
cp "$repo"/scripts/rap182/{Cabin.cpp,turbo.lua} pkg/rap182/
cp /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf pkg/
cp /usr/share/doc/fonts-dejavu-core/copyright pkg/DejaVu-LICENSE.txt
python3 "$repo/scripts/fetch_flightgear_c182.py"
PYTHONPATH="$repo/scripts" python3 - <<'PY'
from pathlib import Path
import shutil
import fetch_flightgear_c182 as f
f.validate_donor(f.DEFAULT_DONOR)
for name in [*f.REQUIRED_FILE_SHA256, "README.md"]:
    path = Path("pkg/donor") / name
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(f.DEFAULT_DONOR / name, path)
PY
x86_64-w64-mingw32-g++-posix -std=c++17 -DNOMINMAX -DIBM=1 -DXPLM200 -DXPLM210 -DXPLM300 -DXPLM301 -DXPLM303 -DXPLM400 -I"$sdk/CHeaders/XPLM" -O2 -static -shared -s pkg/rap182/Cabin.cpp "$sdk/Libraries/Win/XPLM_64.lib" -o pkg/kit/RAPCabin.xpl
python3 "$here/port.py"
makensis -V2 setup.nsi
exe=RAP-Skylane-Beta1-Windows-x64.exe
sha256sum "$exe" | tee "$exe.sha256"
