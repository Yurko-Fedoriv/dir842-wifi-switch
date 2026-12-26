#!/usr/bin/env python3
"""Show which functions the Realtek WLAN driver uses for each 802.11 management frame.

A driver built with client mode has a station table whose OnAssocRsp entry is real code;
an AP-only build points it at a stub. usage: python3 -I tools/clientmode.py VMLINUX
"""
import re, struct, sys

d = open(sys.argv[1], "rb").read()
BASE = 0x80000000
W = struct.unpack(f">{len(d)//4}I", d[:len(d) // 4 * 4])
index = {}
for i, w in enumerate(W):
    if BASE <= w < BASE + len(d):
        index.setdefault(w, []).append(i)


def body(fn, limit=4000):
    """instructions up to and including the first `jr ra` + delay slot"""
    i = (fn - BASE) // 4
    for n in range(limit):
        if W[i + n] == 0x03E00008:
            return W[i:i + n + 2]
    return W[i:i + limit]


names = ["OnAssocReq", "OnAssocRsp", "OnReAssocReq", "OnReAssocRsp", "OnProbeReq", "OnProbeRsp",
         "OnBeacon", "OnATIM", "OnDisassoc", "OnAuth", "OnDeAuth", "OnWmmAct", "DoReserved"]
for name in names:
    hits = [m.start() + 1 for m in re.finditer(b"\0" + name.encode() + b"\0", d)]
    for s in hits:
        refs = index.get(BASE + s, [])
        print(f"{name:13} string@{BASE+s:#x} table refs={len(refs)}")
        for r in refs:
            fn = W[r + 1]
            if BASE <= fn < BASE + len(d) and fn % 4 == 0:
                b = body(fn)
                print(f"    entry@{BASE+r*4:#x} type={W[r-1]:#04x} func={fn:#x} first-return after {len(b)} insns"
                      + ("   STUB: " + " ".join(f"{x:08x}" for x in b) if len(b) <= 4 else ""))
