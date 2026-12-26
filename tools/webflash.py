#!/usr/bin/env python3
"""Upload an image through the stock web upgrade.  usage: tools/webflash.py IMAGE [--check-only]
Runs the same requests as UpdateFirmware.html: POST fwupload.cgi, then GetFirmwareValidation (which starts flashing)."""
import os, subprocess, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hnap import Hnap, field

img = sys.argv[1]
chk = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fwinfo.py"), img, "build/preflash"],
                     capture_output=True, text=True, check=True).stdout
if chk.count("sum16=0x0000") != 2 or "= 0x00000000 (0 = valid)" not in chk or "burn=0x00100000" not in chk or ": BOOTS" not in chk or ": SAFE" not in chk:
    raise SystemExit("image failed the local checks:\n" + chk)
print("local checks passed")
if "--check-only" in sys.argv:
    raise SystemExit
h = Hnap(); h.login(os.environ.get("DIR842_PASSWORD", ""))
b = uuid.uuid4().hex
body = (f'--{b}\r\nContent-Disposition: form-data; name="select_Folder_a"; filename="{os.path.basename(img)}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n").encode() + open(img, "rb").read() + f"\r\n--{b}--\r\n".encode()
import urllib.request
from hnap import BASE
r = urllib.request.Request(BASE + "/fwupload.cgi", body, {"Content-Type": f"multipart/form-data; boundary={b}",
                           "Cookie": f"uid={h.cookie}", "Referer": BASE + "/UpdateFirmware.html"})
with urllib.request.urlopen(r, timeout=120) as f:
    print("upload:", f.status, f.read(300))
v = h.call("GetFirmwareValidation")
print({k: field(v, k) for k in ("GetFirmwareValidationResult", "IsValid", "CountDown")})
