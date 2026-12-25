#!/usr/bin/env python3
"""patch_en2_wide.py <plugin root> <en2hud copy> — CarPlay HUD Wide View on EntryNav2 (after device/hud_wide.py, before build-en2hud.sh).

On NBT the MINI HUD's frames and pictures have fixed numbers (Tf3 0x10, the junction view pair 0x13/0x14, frame 1 = 0x01). On
EntryNav2 nothing is set up for us: en2_main.c creates the instances by name and the HUD hands out its own numbers. So:

  <root>/src/wideview.h   the 1.6 glue's fixed numbers become variables (g_wvTf3, g_wvJv1, g_wvJv2; frame 1 = hud.h's hFrame);
                          with no junction view (g_wvJv1 0) Wide View steps aside and hud.h draws as en2hud does
  <root>/src/hud.h        the no-route picture only with a junction view and hud_en2_idle (en2hud lets the HUD go without a route)
  <en2hud>/en2_main.c     three more instances, "TopFrame3" (frame), "1.JunctionView" / "2.JunctionView" (pictures), the pictures
                          put in TopFrame3; handed to hud.h (en2h_map_wide). Switch en2_wide_off: not created (en2hud as it was).
                          The send queue 128 -> 1024 (a picture is up to 255 C05 parts).
  <en2hud>/en2_hud.cpp    en2h_map_wide
Every edit must match exactly once: a changed source fails the build instead of drawing wrong.
"""
import pathlib
import re
import sys

root, en2 = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])


def patch(path, edits):
    t = path.read_text(encoding="utf-8")
    for old, new, *cnt in edits:
        c = cnt[0] if cnt else 1
        n = t.count(old)
        if n != c:
            sys.exit(f"patch_en2_wide: {path.name}: expected {c}x, found {n}x: {old[:80]!r}")
        t = t.replace(old, new)
    path.write_text(t, encoding="utf-8")


# ---- wideview.h: the glue's numbers as variables (only in the 1.6 glue part; the renderer above it keeps wv::kHandle)
wv = root / "src" / "wideview.h"
t = wv.read_text(encoding="utf-8")
mark = "#ifndef WV_CORE_ONLY  // the 1.6.x glue (hud.h)"
i = t.find(mark)
if i < 0 or t.count(mark) != 1:
    sys.exit("patch_en2_wide: wideview.h: the 1.6 glue marker not found once")
head, glue = t[:i], t[i:]
for old, new, c in (("wv::kHandle2", "g_wvJv2", None), ("wv::kHandle", "g_wvJv1", None),
                    ("kSetVisibility, 0x10,", "kSetVisibility, g_wvTf3,", 2), ("kSetVisibility, 0x01,", "kSetVisibility, hFrame,", 2)):
    n = glue.count(old)
    if n == 0 or (c and n != c):
        sys.exit(f"patch_en2_wide: wideview.h glue: {old!r} found {n}x")
    glue = glue.replace(old, new)
glue = glue.replace("u16 g_wideVis = 0x13;  // the pair's shown half",
                    "u16 g_wvTf3 = 0x10, g_wvJv1 = 0x13, g_wvJv2 = 0x14;  // EntryNav2: the instances en2_main.c created (en2h_map_wide)\n"
                    "u16 g_wideVis = 0x13;  // the pair's shown half", 1)
if "g_wvTf3 = 0x10" not in glue:
    sys.exit("patch_en2_wide: wideview.h: g_wideVis not found")
for fn in ("bool wideRound(const Guide &g) {\n", "bool wideFree() {\n"):
    if glue.count(fn) != 1:
        sys.exit(f"patch_en2_wide: wideview.h: {fn!r} not found once")
    glue = glue.replace(fn, fn + "  if (!g_wvJv1)  // EntryNav2: no junction view of ours: hud.h draws (en2hud)\n    return false;\n")
# 1.1.1 (the user 12/25): the arrow glow (Wide View 1.0.31) as NBT Evo's: switch hud_glow_off (the menu row 화살표 글로우), and with
# the glow on no green blink before the turn (NBT Evo's v2/rgwide.cpp does the same; the 1.6 glue never read the switch)
for old, new in (
        ('    g_wideOpts.blink = !readSwitch("hud_blink_off", 0, 0);\n',
         '    g_wideOpts.blink = !readSwitch("hud_blink_off", 0, 0);\n'
         '    wv::g_glow = !readSwitch("hud_glow_off", 0, 0);  // EntryNav2 1.1.1: the arrow glow (menu, ticked by default)\n'),
        ('    v.blink = on && turn && m <= 50;\n', '    v.blink = on && !wv::g_glow && turn && m <= 50;  // EntryNav2 1.1.1: not with the glow\n')):
    if glue.count(old) != 1:
        sys.exit(f"patch_en2_wide: wideview.h glue: {old.strip()!r} not found once")
    glue = glue.replace(old, new)
wv.write_text(head + glue, encoding="utf-8")

# ---- hud.h: the no-route picture only with a junction view
patch(root / "src" / "hud.h", [
    ("    if (!have && g_enabled) {  // Wide View: no route: the free-driving picture (camera / section, road, song)\n",
     "    if (!have && g_enabled && g_wvJv1 && readSwitch(\"hud_en2_idle\", 0, 0)) {  // Wide View: no route: the free-driving picture\n"
     "      // (EntryNav2: only with the test switch hud_en2_idle, as en2hud's no-route screen: no GPS here, and the session is let go)\n"),
])

# ---- en2_main.c
patch(en2 / "en2_main.c", [
    ("enum { H_FRAME = 1, H_DIST, H_UNIT, H_STREET, H_ICON1, H_ICON2, H_LANE1, H_LANE2, H_MAX };",
     "enum { H_FRAME = 1, H_DIST, H_UNIT, H_STREET, H_ICON1, H_ICON2, H_LANE1, H_LANE2, H_TF3, H_JV1, H_JV2, H_MAX };"),
    ('                                           "1.LaneGuidance", "2.LaneGuidance" };',
     '                                           "1.LaneGuidance", "2.LaneGuidance", "TopFrame3", "1.JunctionView", "2.JunctionView" };'),
    ("static const uint8_t kTypes[H_MAX] = { 0, 8, 1, 1, 1, 4, 4, 4, 4 };",
     "static const uint8_t kTypes[H_MAX] = { 0, 8, 1, 1, 1, 4, 4, 4, 4, 8, 4, 4 };\n"
     "static int g_wide_off; /* switch en2_wide_off: no Wide View instances (en2hud as it was) */"),
    ("#define QN 128\n", "#define QN 1024 /* Wide View: a picture is up to 255 C05 parts */\n"),
    ("static int all_created(void) {\n  return core_created() && g_created_seen[H_LANE1] && g_created_seen[H_LANE2];\n}",
     "static int all_created(void) {\n  return core_created() && g_created_seen[H_LANE1] && g_created_seen[H_LANE2] &&\n"
     "         (g_wide_off || (g_created_seen[H_TF3] && g_created_seen[H_JV1] && g_created_seen[H_JV2]));\n}"),
    ("    for (int h = 1; h < H_MAX; h++) {\n      if (g_created_seen[h])\n        continue;\n",
     "    g_wide_off = sw_exists(\"en2_wide_off\");\n"
     "    for (int h = 1; h < H_MAX; h++) {\n      if (g_created_seen[h] || (g_wide_off && h >= H_TF3))\n        continue;\n"),
    ('  elog("instances: frame %u distance %u unit %u street %u picture %u/%u lanes %u/%u", g_inst[H_FRAME], g_inst[H_DIST],\n'
     '       g_inst[H_UNIT], g_inst[H_STREET], g_inst[H_ICON1], g_inst[H_ICON2], g_inst[H_LANE1], g_inst[H_LANE2]);',
     '  elog("instances: frame %u distance %u unit %u street %u picture %u/%u lanes %u/%u, Wide View frame %u junction view %u/%u%s",\n'
     '       g_inst[H_FRAME], g_inst[H_DIST], g_inst[H_UNIT], g_inst[H_STREET], g_inst[H_ICON1], g_inst[H_ICON2], g_inst[H_LANE1],\n'
     '       g_inst[H_LANE2], g_inst[H_TF3], g_inst[H_JV1], g_inst[H_JV2], g_wide_off ? " (en2_wide_off)" : "");\n'
     '  if (!g_wide_off && !(g_inst[H_TF3] && g_inst[H_JV1] && g_inst[H_JV2])) {\n'
     '    elog("Wide View: the HUD gave no TopFrame3 / junction view pair: the plain en2hud drawing");\n'
     '    g_inst[H_TF3] = g_inst[H_JV1] = g_inst[H_JV2] = 0;\n  }'),
    ("  static const uint16_t kRole[H_MAX] = { 0, 0, 5, 2, 3, 4, 4, 4, 4 };\n  for (int h = H_DIST; h < H_MAX; h++) {\n"
     "    if (!g_inst[h])\n      continue;\n    uint8_t b[7];\n    put_be16(b, g_inst[H_FRAME]);",
     "  static const uint16_t kRole[H_MAX] = { 0, 0, 5, 2, 3, 4, 4, 4, 4, 0, 4, 4 };\n  for (int h = H_DIST; h < H_MAX; h++) {\n"
     "    if (!g_inst[h] || h == H_TF3)\n      continue;\n    uint8_t b[7];\n"
     "    put_be16(b, g_inst[h >= H_JV1 ? H_TF3 : H_FRAME]); /* Wide View: the junction view pair in TopFrame3 */"),
    ("  static const uint8_t kVis[H_MAX] = { 0, 0, 1, 1, 1, 0, 1, 0, 1 };",
     "  static const uint8_t kVis[H_MAX] = { 0, 0, 1, 1, 1, 0, 1, 0, 1, 0, 0, 0 };"),
    ("  en2h_attach(g_self, g_dev);\n  elog(\"HUD session open: hud.h draws now\");",
     "  en2h_map_wide(g_inst[H_TF3], g_inst[H_JV1], g_inst[H_JV2]);\n  en2h_attach(g_self, g_dev);\n"
     "  elog(g_inst[H_JV1] ? \"HUD session open: Wide View draws now (one picture in the junction view)\" : \"HUD session open: hud.h draws now\");"),
])
t = (en2 / "en2_main.c").read_text(encoding="utf-8")
m = re.search(r"\nvoid en2h_map\([^;]*;\n", t)
if not m:
    sys.exit("patch_en2_wide: en2_main.c: the en2h_map declaration not found")
t = t[:m.end()] + "void en2h_map_wide(uint16_t tf3, uint16_t jv1, uint16_t jv2); /* Wide View (en2_hud.cpp) */\n" + t[m.end():]
(en2 / "en2_main.c").write_text(t, encoding="utf-8")

# ---- en2_hud.cpp
patch(en2 / "en2_hud.cpp", [
    ("void en2h_nav(int active) {",
     "void en2h_map_wide(uint16_t tf3, uint16_t jv1, uint16_t jv2) {  // Wide View: 0 0 0 = none (hud.h draws)\n"
     "  hud::g_wvTf3 = tf3;\n  hud::g_wvJv1 = jv1;\n  hud::g_wvJv2 = jv2;\n  hud::g_wideVis = jv1;\n  hud::g_wideShown = false;\n"
     "  hud::g_wideHash = 0;\n}\n\nvoid en2h_nav(int active) {"),
])
print("patch_en2_wide: wideview.h, hud.h, en2_main.c, en2_hud.cpp")
