#!/usr/bin/env python3
"""List kernel functions whose code differs between two builds, ignoring moved addresses.
usage: python3 -I tools/kerneldiff.py TREE_A TREE_B"""
import struct, sys

def load(t):
    r = f"{t}/sdk/rtl819x/linux-2.6.30/"
    d = open(r + "rtkload/vmlinux_img", "rb").read()
    s = sorted({(int(x, 16), n) for x, k, n in (l.split()[:3] for l in open(r + "System.map")) if k in "tT" and x >= "80000000"})
    f = {}
    for (x, n), (y, _) in zip(s, s[1:]):
        o, e = x - 0x80000000, y - 0x80000000
        if e <= len(d) and e > o:
            w = list(struct.unpack(f">{(e - o) // 4}I", d[o:o + (e - o) // 4 * 4]))
            while w and w[-1] == 0:
                w.pop()
            f.setdefault(n, []).append(w)
    return f

# keep the opcode of jumps and lui; report changed 16-bit immediates separately (addresses, but also structure offsets)
norm = lambda w: (w >> 26) << 26 if w >> 26 in (2, 3) else w & 0xffff0000 if w >> 26 >= 8 else w
A, B = load(sys.argv[1]), load(sys.argv[2])
code = [n for n in A if n in B and sorted([norm(x) for x in w] for w in A[n]) != sorted([norm(x) for x in w] for w in B[n])]
print("only in A:", len([n for n in A if n not in B])); print("only in B:", sorted(n for n in B if n not in A))
print("code differs:", sorted(n for n in code if not n.startswith(("__initcall", "__setup"))))
# loads/stores/adds whose base register is not a just-loaded address: small immediates are structure offsets
off = {}
for n in A:
    if n in B and n not in code and len(A[n]) == len(B[n]) == 1:
        for x, y in zip(A[n][0], B[n][0]):
            i, j = x & 0xffff, y & 0xffff
            if x != y and x >> 26 >= 8 and x >> 26 != 15 and i < 0x400 and j < 0x400 and (x >> 21) & 31 not in (28,):
                off.setdefault(n, []).append((hex(i), hex(j)))
print("small offsets differ:", {k: v[:4] for k, v in list(off.items())[:60]}, len(off))
