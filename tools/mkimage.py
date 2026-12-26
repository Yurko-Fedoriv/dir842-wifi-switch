#!/usr/bin/env python3
"""Assemble a DIR-842 B1 image (cr6c kernel + r6cr rootfs + D-Link hardware ID trailer).

usage: mkimage.py OUT --kernel cr6c-body --rootfs squashfs [--rootfs-offset 0x270000]
KERNEL is the section body as split by fwinfo.py, or rtkload's output without header. Refuses images that
do not fit the flash map, and always uses fixed burn addresses so the bootloader area is never touched.
"""
import argparse, struct

KERNEL_AT, FLASH_END, LOAD = 0x100000, 0x800000, 0x80500000


def pad(b, n, fill=b"\0"):
    return b + fill * (-len(b) % n)


def sum16(b):
    return sum(struct.unpack(f">{len(b)//2}H", b)) & 0xFFFF


def section(sig, start, burn, body, checksummed):
    if not checksummed:
        body = pad(body, 2)
        body += struct.pack(">H", -sum16(body) & 0xFFFF)
    assert sum16(body) == 0, f"{sig}: bad checksum"
    return struct.pack(">4sIII", sig, start, burn, len(body)) + body


def boot_rootfs(sqfs):
    """Pad to 4 KiB and store the length where the bootloader looks for it (the squashfs mkfs_time field).

    check_rootfs_image() reads a big-endian word at offset 8, adds 640 + 2, and sums that many bytes. A real
    timestamp there makes it read gigabytes past the flash and hang, so this step is not optional."""
    b = bytearray(pad(sqfs, 4096))
    assert b[:4] == b"hsqs"
    b[8:12] = struct.pack(">I", len(b) - 640)
    return bytes(b)


def trailer(img):
    t = b"".join(bytes([k, len(v)]) + v for k, v in enumerate((b"DIR-842", b"B1", b"WW", b"A1")))
    t += b" \0a+"[:-(len(img) + len(t)) % 4]   # ncc_att_hwid pads by over-reading the string " "
    t += b"\x04\x02" + struct.pack(">H", len(t) + 4)
    x = 0
    for (w,) in struct.iter_unpack(">I", img + t):
        x ^= w
    return t + struct.pack(">I", x)


def build(kernel, rootfs, rootfs_at, kernel_sum=False, rootfs_sum=False):
    k = section(b"cr6c", LOAD, KERNEL_AT, kernel, kernel_sum)
    r = section(b"r6cr", rootfs_at + 0x60000, rootfs_at, rootfs, rootfs_sum)
    img = k + r
    if len(img) % 4:
        raise SystemExit("sections are not word aligned")
    assert KERNEL_AT + len(k) <= rootfs_at, f"kernel too big: {len(k):#x} > {rootfs_at-KERNEL_AT:#x}"
    assert rootfs_at + len(r) <= FLASH_END, f"rootfs too big: {len(r):#x}"
    print(f"kernel {len(k):#x} of {rootfs_at-KERNEL_AT:#x}, rootfs {len(r):#x} of {FLASH_END-rootfs_at:#x}")
    return img + trailer(img)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out"); a.add_argument("--kernel", required=True); a.add_argument("--rootfs", required=True)
    a.add_argument("--kernel-has-sum", action="store_true"); a.add_argument("--rootfs-has-sum", action="store_true")
    a.add_argument("--rootfs-offset", type=lambda s: int(s, 0), default=0x270000)
    o = a.parse_args()
    r = open(o.rootfs, "rb").read()
    if not o.rootfs_has_sum:
        r = boot_rootfs(r)
    img = build(open(o.kernel, "rb").read(), r, o.rootfs_offset, o.kernel_has_sum, o.rootfs_has_sum)
    open(o.out, "wb").write(img)
    print(f"wrote {o.out}, {len(img)} bytes")
