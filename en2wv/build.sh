#!/usr/bin/env bash
# en2wv/build.sh <base> <cerary> <wide view> <dist> [version] [target]
#   base      : MINI-Custom-App-Installer checkout with the split-out sources put back (patch/, upstream/, tools/nbt-aahud)
#   cerary    : cerary/mini-entrynav2-carplay-hud checkout (include/vmost_api.h)
#   wide view : shinjy0720/Carplay-Hud-Wide-View checkout (device/: the Wide View renderer and its 1.6 glue)
#   dist      : output; dist/en2hud/bin/mini_hud
#   target    : as build-en2hud.sh (default the car's ARMv7; "native" for the host tests)
# The same plugin source as the MINI custom CarPlay HUD (1.6.5 + the MINI patch chain), Wide View on it (device/hud_wide.py), then
# the EntryNav2 transport (the installer's tools/en2hud) with Wide View's instances (en2wv/patch_en2_wide.py).
set -euo pipefail
BASE=$(cd "$1" && pwd)
CER=$(cd "$2" && pwd)
WV=$(cd "$3" && pwd)
DIST="$4"
VER="${5:-dev}"
TGT="${6:-arm-linux-gnueabihf.2.15}"
HERE="$(cd "$(dirname "$0")" && pwd)"
ZIP="${EN2WV_UPSTREAM_ZIP:-upstream/nbtevo-carplay-advanced-1.6.5.zip}"

W=$(mktemp -d)
trap '[ -n "${KEEP_WORK:-}" ] && echo "work: $W" || rm -rf "$W"' EXIT
echo "== upstream $ZIP + the MINI patch chain"
unzip -q "$BASE/$ZIP" -d "$W/work"
ROOT=$(dirname "$(find "$W/work" -maxdepth 2 -name build.sh | head -1)")
(cd "$BASE" && tools/nbt-aahud/apply-hud-patches.sh "$ROOT") > "$W/chain.log" 2>&1 || { tail -30 "$W/chain.log"; exit 1; }
tail -1 "$W/chain.log"
echo "== Wide View (device/hud_wide.py)"
python3 "$WV/device/hud_wide.py" "$ROOT"
echo "== EntryNav2 copy (en2wv/patch_en2_wide.py)"
E="$BASE/tools/en2hud-wv"   # next to tools/cphud (build-en2hud.sh links ../cphud/vmost_stub.c)
rm -rf "$E" && cp -r "$BASE/tools/en2hud" "$E"
python3 "$HERE/patch_en2_wide.py" "$ROOT" "$E"
bash "$E/build-en2hud.sh" "$ROOT" "$CER" "$DIST" "$VER" "$TGT"
rm -rf "$E"
