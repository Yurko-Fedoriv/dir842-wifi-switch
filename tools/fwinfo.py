#!/usr/bin/env python3
"""Parse a DIR-842 B1 image (Realtek cr6c kernel + r6cr rootfs) and split it.

usage: python3 -I tools/fwinfo.py IMAGE OUTDIR
"""
import lzma, os, struct, sys


def sum16(b):
    if len(b) % 2:
        b += b"\0"
    return sum(struct.unpack(f">{len(b)//2}H", b)) & 0xFFFF


img = open(sys.argv[1], "rb").read()
out = sys.argv[2]
os.makedirs(out, exist_ok=True)
off = 0
sections = []
while img[off:off + 4] in (b"cr6c", b"cs6c", b"r6cr", b"w6cg"):
    sig, start, burn, size = struct.unpack(">4sIII", img[off:off + 16])
    body = img[off + 16:off + 16 + size]
    print(f"{off:#08x} {sig.decode()} start={start:#010x} burn={burn:#010x} len={size:#x} sum16={sum16(body):#06x} (0 = valid)")
    open(os.path.join(out, sig.decode() + ".bin"), "wb").write(body)
    if sig in (b"cr6c", b"cs6c"):
        i = body.find(b"\x5d\x00\x00")
        while i != -1:
            try:
                k = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE).decompress(body[i:])
                if len(k) > 1 << 20:
                    print(f"  kernel lzma at +{i:#x}, {len(k)} bytes unpacked")
                    open(os.path.join(out, "vmlinux.bin"), "wb").write(k)
                    break
            except lzma.LZMAError:
                pass
            i = body.find(b"\x5d\x00\x00", i + 1)
    sections.append((sig, burn, size + 16))
    off += 16 + size
# What the bootloader itself checks at power-on (check_system_image / check_rootfs_image in utility.c)
root = open(os.path.join(out, "r6cr.bin"), "rb").read()
n = struct.unpack(">I", root[8:12])[0] + 640 + 2
ok = root[:4] in (b"hsqs", b"sqsh") and n == len(root) and sum16(root[:n]) == 0
print(f"bootloader rootfs check: length field covers {n:#x} of {len(root):#x} bytes: {'BOOTS' if ok else 'WOULD NOT BOOT'}")
# The bootloader (with recovery), MAC addresses, calibration and settings all live below 0x100000.
safe = ([x[0] for x in sections] == [b"cr6c", b"r6cr"] and sections[0][1] == 0x100000
        and 0x100000 + sections[0][2] <= sections[1][1] and sections[1][1] + sections[1][2] <= 0x800000
        and len(img) - off <= 64)
print(f"write protection check: {'SAFE' if safe else 'UNSAFE'} (kernel + rootfs only, nothing below 0x100000)")
trailer = img[off:]
print(f"{off:#08x} trailer {len(trailer)} bytes: {trailer.hex(' ')}")
# hostTools/ncc_att_hwid.c: TLV hardware id, padding, TLV 4 (total length), then a word that makes XOR32(file) == 0
x = 0
for (w,) in struct.iter_unpack(">I", img + b"\0" * (-len(img) % 4)):
    x ^= w
i = 0
while i + 2 <= len(trailer) - 4 and trailer[i] in (0, 1, 2, 3):
    print("  id", {0: "model", 1: "hw", 2: "region", 3: "cfg"}[trailer[i]], trailer[i + 2:i + 2 + trailer[i + 1]].decode())
    i += 2 + trailer[i + 1]
print(f"  xor32 of whole file = {x:#010x} (0 = valid)")
open(os.path.join(out, "trailer.bin"), "wb").write(trailer)
