#!/usr/bin/env python3
"""Host test of the EntryNav2 Wide View build against the installer's fake vmostd + HUD (tools/en2hud/test/fake_vmost.c).

  test_wide.py <mini_hud built with EN2_FAKE_VMOST> <switch dir> <tmp dir>

A CarPlay route (iAP2 0x5202 + 0x5201 on carplay_rgd.sock) →
  * the 8 en2hud instances and the 3 of Wide View created by name (TopFrame3, 1./2.JunctionView), the pair put in TopFrame3;
  * the guidance as one picture: C05 parts (bitmap kind 0x83) on the junction view, TopFrame3 shown, frame 1 hidden;
  * no polygon arrow (hud.h's own drawing steps aside), every HUD call through the packetizer, nothing to instance 0;
  * the factory navigation shows something → ours hidden; the route ends → released; SIGTERM → clean exit.
"""
import os
import signal
import socket
import struct
import subprocess
import sys
import time

BIN, SW, TMP = sys.argv[1:4]
LOG = os.path.join(TMP, "fake-most.log")


def tlv(i, d):
    return struct.pack(">HH", len(d) + 4, i) + d


def s(x):
    return x.encode() + b"\0"


def iap2(mid, params):
    body = b"".join(params)
    return struct.pack(">BBHH", 0x40, 0x40, len(body) + 6, mid) + body


def send(name, pkt):
    c = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    c.sendto(pkt, os.path.join(TMP, name))
    c.close()


def tx():
    out = []
    with open(LOG) as f:
        for ln in f:
            p = ln.split()
            if p and p[0] == "TX" and len(p) >= 8:
                out.append(dict(fb=p[2], fkt=int(p[4], 16), op=int(p[5], 16), pack=p[6], data=p[8] if len(p) > 8 else ""))
    return out


fails = 0


def check(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += 0 if cond else 1


def wait_for(pred, secs, what):
    t0 = time.time()
    while time.time() - t0 < secs:
        if pred():
            return True
        time.sleep(0.2)
    check(False, what)
    os.system(f"tail -n 40 {TMP}/minihud.log; tail -n 20 {LOG}")
    proc.kill()
    sys.exit(1)


os.makedirs(SW, exist_ok=True)
for name, val in {"hud_guidance": "", "hud_car": "mini_hud", "hud_layout": "6wa", "hud_tx": "0"}.items():
    open(os.path.join(SW, name), "w").write(val)
proc = subprocess.Popen([BIN, "-v"], env=dict(os.environ, FAKE_LOG=LOG), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
wait_for(lambda: os.path.exists(os.path.join(TMP, "carplay_rgd.sock")), 5, "carplay_rgd.sock bound")

send("carplay_rgd.sock", iap2(0x5202, [tlv(1, b"\x00\x00"), tlv(2, s("Turn right onto 테헤란로")), tlv(3, b"\x02"), tlv(4, s("테헤란로")),
                                     tlv(5, struct.pack(">I", 450)), tlv(8, b"\x00"), tlv(9, b"\x00"), tlv(11, struct.pack(">h", 90))]))
send("carplay_rgd.sock", iap2(0x5201, [tlv(1, b"\x01"), tlv(3, s("강남대로")), tlv(10, struct.pack(">I", 450)), tlv(11, s("450 m")),
                                     tlv(12, b"\x01"), tlv(13, b"\x00\x00")]))
wait_for(lambda: any(m["fkt"] == 0xC05 for m in tx()), 20, "a picture sent (C05)")
time.sleep(3)
T = tx()
creates = [m for m in T if m["fkt"] == 0x200]
names = [bytes.fromhex(m["data"][10:]).rstrip(b"\0").decode() for m in creates]
check(names[:8] == ["TopFrame", "Distance", "Unit", "ComingStreet", "1.GuidingIcon", "2.GuidingIcon", "1.LaneGuidance", "2.LaneGuidance"],
      "the en2hud instances created")
check(names[8:] == ["TopFrame3", "1.JunctionView", "2.JunctionView"], f"Wide View's instances created: {names[8:]}")
# the fake HUD numbers instance = 0x10 + our handle: TopFrame3 0x19, junction view 0x1a / 0x1b, frame 1 0x11
check(any(m["fkt"] == 0x22B and m["data"].startswith("0019001a") for m in T) and any(m["fkt"] == 0x22B and m["data"].startswith("0019001b")
                                                                                      for m in T), "the junction view pair put in TopFrame3")
pics = [m for m in T if m["fkt"] == 0xC05]
check(pics and all(m["data"][:4] in ("001a", "001b") for m in pics), "the picture on the junction view pair")
check(all(m["data"][12:14] == "83" for m in pics), "bitmap kind 0x83")
parts = {int(m["data"][14:16], 16) for m in pics if m["data"].startswith("001a")}
check(len(parts) >= 3, f"one picture in {len(parts)} C05 parts")
check(any(m["fkt"] == 0x204 and m["data"] == "001901" for m in T), "TopFrame3 shown")
check(any(m["fkt"] == 0x204 and m["data"] == "001100" for m in T), "frame 1 hidden")
check(not any(m["fkt"] == 0x21D for m in T), "no polygon arrow (hud.h's drawing steps aside)")
check(all(m["pack"] == "2" for m in T if m["fb"] == "82"), "every HUD call through the packetizer")
check(not any(m["data"].startswith("0000") for m in T if m["fb"] == "82" and m["fkt"] != 0x300), "no call to instance 0")
log = open(os.path.join(TMP, "minihud.log")).read()
check("Wide View draws now" in log, "logged: Wide View draws")

n1 = len(tx())
send("hud_oem_obs.sock", struct.pack("<2sBBHHHH", b"OM", 1, 1, 0x204, 0x40, 0, 0x08))
time.sleep(1.5)
check(any(m["fkt"] == 0x204 and m["data"] in ("001100", "001900") for m in tx()[n1:]), "yields to the factory navigation")
send("hud_oem_obs.sock", struct.pack("<2sBBHHHH", b"OM", 2, 0, 0x203, 0x40, 0, 0x08))

send("carplay_rgd.sock", iap2(0x5201, [tlv(1, b"\x00")]))  # the route ends
wait_for(lambda: sum(1 for m in tx() if m["fkt"] == 0x203) >= 11, 40, "instances released after the route")
check(True, "the 11 instances released after the route")

proc.send_signal(signal.SIGTERM)
rc = proc.wait(10)
check(rc == 0, f"clean exit on SIGTERM (rc {rc})")
print("passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
