#!/usr/bin/env bash
# en2wv/menu/build_menu.sh <out> [target]: the EntryNav2 iDrive menu plugin (MiniHudMenu) into <out>/MiniHudMenu-<place>/:
#   libMiniHudMenu.so, MiniHudMenu.xml, MiniHudMenu.manifest, MiniHudMenu_ALL_Texts.zip, MiniHudMenu_ALL_Images.zip
# target: a zig target (default the car's, arm-linux-gnueabihf.2.15 as mini_hud) or "native" (host tests: rows.inc only + a host .so).
# Linked against stand-ins of BMW's libAppFramework.A.so / libCoreFramework.A.so (every bmw:: symbol it uses, as an empty function):
# on the car the HMI has the real ones loaded. No C++ runtime: placement new only, malloc / free from libc.
set -euo pipefail
OUT="$1"
TGT="${2:-arm-linux-gnueabihf.2.15}"
HERE="$(cd "$(dirname "$0")" && pwd)"
ZIG="${ZIG:-zig}"
command -v "$ZIG" >/dev/null 2>&1 || ZIG="python3 -m ziglang"
NM="${NM:-$(command -v llvm-nm || echo nm)}"   # (zig has no nm): llvm-nm reads any ELF; readelf too
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
python3 "$HERE/make_menu.py" "$W/gen"
if [ "$TGT" = native ]; then T=(); else T=(-target "$TGT" -mcpu=cortex_a15+neon); fi
CF=(-O2 -fPIC -fno-exceptions -fno-rtti -fno-threadsafe-statics -fvisibility=hidden -Wall -Werror -Wno-unused-function -I"$W/gen")
$ZIG c++ "${T[@]}" "${CF[@]}" ${MHM_DEFS:-} -c "$HERE/mhm.cpp" -o "$W/mhm.o"
# the framework stand-ins: one empty function per bmw:: symbol the object needs
mkdir -p "$W/stubs"
: > "$W/stubs/fw.c"
for s in $($NM -u "$W/mhm.o" 2>/dev/null | awk '{print $NF}' | grep '^_ZN3bmw' || true); do
  printf 'void %s(void) {}\n' "$s" >> "$W/stubs/fw.c"
done
[ -s "$W/stubs/fw.c" ] || { echo "no bmw:: imports found"; exit 1; }
$ZIG cc "${T[@]}" -shared -fPIC -o "$W/stubs/libAppFramework.A.so" -Wl,-soname,libAppFramework.A.so "$W/stubs/fw.c"
echo 'void mhm_core_stub(void) {}' > "$W/stubs/core.c"
$ZIG cc "${T[@]}" -shared -fPIC -o "$W/stubs/libCoreFramework.A.so" -Wl,-soname,libCoreFramework.A.so "$W/stubs/core.c"
$ZIG cc "${T[@]}" -O2 -s -Wl,--gc-sections -shared -fPIC -nostdlib++ -o "$W/libMiniHudMenu.so" -Wl,-soname,libMiniHudMenu.so -Wl,--no-undefined \
  "$W/mhm.o" -L"$W/stubs" -Wl,--no-as-needed -l:libAppFramework.A.so -l:libCoreFramework.A.so -Wl,--as-needed -lpthread -lc
# what it needs of the car: libc / libpthread and the framework only (no libstdc++ / libc++)
NEED=$(readelf -d "$W/libMiniHudMenu.so" | awk '/NEEDED/{print $NF}' | tr -d '[]' | tr '\n' ' ')
echo "libMiniHudMenu.so needs: $NEED"
case "$NEED" in *c++*|*stdc*) echo "FAIL: a C++ runtime is needed"; exit 1;; esac
for f in MiniHudMenu_create MiniHudMenu_destroy pluginAppInfo; do
  $NM -D --defined-only "$W/libMiniHudMenu.so" | grep -qw "$f" || { echo "FAIL: $f not exported"; exit 1; }
done
for place in connected media; do
  D="$OUT/MiniHudMenu-$place"
  rm -rf "$D" && mkdir -p "$D"
  cp "$W/libMiniHudMenu.so" "$W/gen/$place/MiniHudMenu.xml" "$W/gen/$place/MiniHudMenu.manifest" \
     "$W/gen/MiniHudMenu_ALL_Texts.zip" "$W/gen/MiniHudMenu_ALL_Images.zip" "$D/"
done
echo "built: $OUT/MiniHudMenu-connected, $OUT/MiniHudMenu-media ($(stat -c %s "$W/libMiniHudMenu.so") bytes)"
