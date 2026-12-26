#!/usr/bin/env python3
"""Copy a flash partition off the router and verify it by MD5.  usage: backup-flash.py HOST MTD OUT"""
import base64, hashlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsh import run
host, mtd, out = sys.argv[1:4]
dev = f"/dev/{mtd}ro"
rc, t = run(f"openssl md5 < {dev}; uuencode -m x < {dev}; openssl md5 < {dev}", host, timeout=100)
sums = re.findall(r"\b[0-9a-f]{32}\b", t)
body = t[t.index("begin-base64"):].split("\n", 1)[1].split("\n====", 1)[0]
data = base64.b64decode(body)
got = hashlib.md5(data).hexdigest()
print(f"{mtd}: rc={rc} {len(data)} bytes, router {sums}, local {got}")
if set(sums) != {got}:
    raise SystemExit("MISMATCH, not saved")
fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, data) if len(data) < 1 << 30 else None
os.close(fd)
print("saved", out)
