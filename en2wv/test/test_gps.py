#!/usr/bin/env python3
"""Host test: the car's GNSS (en2_gps.c) -> the cameras, with the no-route screen on (12/19).

  test_gps.py <mini_hud built with EN2_FAKE_VMOST and EN2_GPS_PATH=<ring>> <switch dir> <tmp dir> <ring> <cameras.bin>

A made-up 0x6048 GNSS ring drives north at 60 km/h towards a camera of the list: the renderer stays up (the no-route screen used to
fault on Linux, Wide View 1.0.7), takes the position from the ring (the zone check's line) and draws pictures.
"""
import os, shutil, struct, subprocess, sys, time

BIN, SW, TMP, RING, DB = sys.argv[1:6]
for d in (SW, TMP):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
for n, v in {"hud_guidance": "", "hud_car": "mini_hud", "hud_layout": "6wa", "hud_tx": "0", "hud_adas": "1", "hud_debug": "1",
             "hud_en2_idle": ""}.items():
    open(os.path.join(SW, n), "w").write(v)
shutil.copy(DB, os.path.join(SW, "cameras.bin"))
b = open(DB, "rb").read()
off, = struct.unpack_from("<I", b, 36)
clat, clon = struct.unpack_from("<ii", b, off)  # the first camera of the list


def ring(lat, lon, stamp):
    r = bytearray(0x6048)
    s = 0x48 + 2 * 0x600
    struct.pack_into("<QddfI", r, s, stamp, lat, lon, 0.0, 3)
    struct.pack_into("<f", r, s + 40, 16.7)
    struct.pack_into("<fI", r, s + 48, 0.0, 5)
    open(RING + ".t", "wb").write(r)
    os.replace(RING + ".t", RING)


LOG = os.path.join(TMP, "fake-most.log")
p = subprocess.Popen([BIN, "-v"], env=dict(os.environ, FAKE_LOG=LOG), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
lat = (clat - 400) / 1e5
for i in range(16):
    ring(lat, clon / 1e5, 1000 + i)
    lat += 0.00015
    time.sleep(0.5)
alive = p.poll() is None
p.terminate()
p.wait(10)
log = open(os.path.join(TMP, "minihud.log"), errors="replace").read()
pics = sum(1 for l in open(LOG) if l.split()[4:5] == ["c05"])
ok = [(alive, "renderer up with the no-route screen"), (f",{clon} heading 0 60 km/h" in log, "position from the GNSS ring"),
      (pics > 0, f"pictures drawn ({pics})")]
for c, w in ok:
    print(("ok   " if c else "FAIL ") + w)
if not all(c for c, _ in ok):
    print(log[-2000:])
    sys.exit(1)
print("passed")
