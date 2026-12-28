[한국어](README.md) · **English**

# EntryNav2 CarPlay HUD Wide View

CarPlay HUD Wide View (for NBT Evo, [Carplay-Hud-Wide-View](https://github.com/shinjy0720/Carplay-Hud-Wide-View)) moved to the HUD of **EntryNav2 (MINI F5x)**.
It draws CarPlay route guidance as **one picture** in the HUD's junction-view slot (250 × 116): arrow, distance, road name, arrival time and remaining distance, lanes, a blink before the turn.

- **Current version: 1.1.6** (based on Wide View `v1.1.31`) · tag `en2wv-V<version>`
- Installing: [MINI Custom App Installer](https://github.com/shinjy0720/MINI-Custom-App-Installer) → EntryNav2 → **EntryNav2 CarPlay HUD** tab → Wide View.
- Some parts are not yet confirmed in a car (see "Not known yet").

## What it shows

The same picture as the NBT Evo edition (CP Wide View). Every situation, shot in the CP simulator:

- **Arrow glow** (base 1.0.31+): the outline's colour by the distance left (blue → yellow-green → amber → orange → red), on by default; with it on there is no green blink before the turn. Turned off with the menu's 경로 안내중 › 상단 표시 › 화살표 글로우 row (the file `hud_glow_off`)
- Average-speed zones over the whole top, the lanes in the next-turn row
- Junction pictures (tunnel, underpass, overpass, bridge, toll gate; base 1.1.27+), fork arrows (1.1.30+), up to 8 lanes (with the direction TMAP highlights, 1.1.29+), long road names sliding at 16 px
- Speed cameras (the car's GPS + cameras.bin, below; the NBT edition's app-screen reading is not on EntryNav2 yet — being looked into with the installer's "screen capture test")
- No route (`hud_en2_idle`): larger cameras and zones, song or car, seasonal themes

![Every situation](https://raw.githubusercontent.com/shinjy0720/Carplay-Hud-Wide-View/main/docs/images/wideview-0.2-situations.png)

## Speed cameras (the car's GPS, 0.1.0-beta.8+)
- The car's GPS is only read, from `/dev/shm/Shm_GnsssvGpsInfo` (two equal reads, stale after 5 s). Cameras and average-speed zones come from the payload's `cameras.bin`.
- Shown during guidance and when `hud_en2_idle` (the no-route screen) is on. Cars without that GPS show no cameras.

## Structure
- Drawing: the same source as the MINI custom CarPlay HUD (nbtevo-carplay-advanced 1.6.5 + MINI patches) with the Wide View picture on top (`device/hud_wide.py`, a fixed tag).
- Sending: the installer's EntryNav2 transport (`tools/en2hud`: OEM libvmostclient, cerary hud_bridge order), with the Wide View slot added (`en2wv/patch_en2_wide.py`):
  - three more instances: `TopFrame3` (frame), `1.JunctionView` / `2.JunctionView` (picture pair), the pair put into TopFrame3.
  - slots that had fixed numbers on NBT (0x10, 0x13/0x14, frame 1) take the numbers EntryNav2 hands out.
  - if the HUD does not give that slot (refused or missing), Wide View steps aside and the en2hud drawing (polygon arrows) is used.
  - send queue 128 → 1024 (one picture is up to 255 C05 pieces).
- The payload format is en2hud's (`mini-en2hud-payload-V<version>.zip`, `en2hud/bin/mini_hud`), so the app's 'EntryNav2 CarPlay HUD' tab ③ installs it the same way.

## Switches (`/var/local/data/minihud/`)
- `en2_wide_off`: no Wide View slot (plain en2hud).
- `hud_en2_idle`: keep the HUD without a route (test). Wide View draws its no-route picture only then.
- Every other en2hud and Wide View switch as before (`hud_eta_off`, `hud_blink_off`, `wideview_car` …).

## iDrive menu 'CP HUD advanced settings' (0.1.0-beta.3+, test)
- An HMI plugin `MiniHudMenu` (`en2wv/menu/`, our code) with the same rows as the NBT Evo Wide View menu, changed straight from the EntryNav2 iDrive.
  - CP HUD advanced settings: show CarPlay guidance on the HUD · Wide View (HUD) › · vehicle and HUD type › · HUD debug log
  - Wide View (HUD): Wide View picture (`en2_wide_off`) · speed cameras (`hud_adas`, shared) · song 5 s (shared) · album art · scrolling long names · with a route › · without a route ›
    - with a route › above: lanes · arrival and distance · blink before the turn · orange arrow when speeding · give way to the camera warning
    - with a route › under: next turn (`hud_next_off`)
    - without a route › above: car moves · centre picture (`wideview_car`: song always / on a change / nothing / F56 · F55 · F57 · F54 · F60)
    - without a route › under: district, road, drive time
  - Vehicle type (`hud_car`)
  - Each row is one file in `/var/local/data/minihud` (the same files the app sets). NBT-only rows (climate, revs, gear, cluster, diagnostics) are left out.
- Installing: the app's 'EntryNav2 CarPlay HUD' tab ③ 'menu on (Connected / Media)' → `/opt/hmi/data/ro/Plugins/MiniHudMenu` + reboot. 'menu off' removes it.
  - Position: Connected = insertStateID 50 / focus 7514 as on NBT Evo, Media = entry-aad's 20 / 2270. If it does not show in Connected, use Media.
- Safety: if the plugin starts 3 times in a row without lasting 60 s, it does not register its rows (`menu_starts`). Log `/tmp/minihud-menu.log`.
- Tests (CI): `en2wv/menu/test/test_menu.py` — a fake PluginApp: vtable slot 22 onInit, pressing rows, files and ticks, radio rows, the safety, XML references.
  Build `en2wv/menu/build_menu.sh <out>` (zig, glibc 2.15 ARMv7, no C++ runtime, linked against empty stand-in framework libraries).

## Not known yet (before a car)
- iDrive menu: whether the EntryEVO HMI takes the Connected position (50 / 7514) and loads the plugin (expected, same framework as entry-aad).
- Whether the EntryNav2 HUD hands out instances named `TopFrame3`, `1./2.JunctionView` (the NBT MINI HUD has that slot: 0x10, 0x13/0x14 250 × 116).
- Whether EntryNav2 takes the C05 bitmap (0x83) with the same OpType.
- Logs: in `/tmp/minihud.log` the `instances: … Wide View frame … junction view …` line, `Wide View draws now` / `the plain en2hud drawing`.

## Build and release
- When `VERSION` changes on main, `.github/workflows/release.yml` runs the tests (a fake vmostd: Wide View and the original en2hud tests with `en2_wide_off`, ARM under qemu) and
  makes the `en2wv-V<version>` pre-release. `WIDEVIEW_REF` is bumped with every CP Wide View release.
- Local: `en2wv/build.sh <installer checkout (+ patch/ upstream/ tools/nbt-aahud)> <cerary> <carplay-hud-wide-view> <dist> [version] [native]`

## Licence
nbtevo-carplay-advanced (st1ng), cerary hud_bridge and Wide View are all PolyForm Noncommercial 1.0.0 — free, with attribution, not for sale.
