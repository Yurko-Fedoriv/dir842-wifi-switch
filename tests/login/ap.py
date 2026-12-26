"""A pretend WPA2 access point for psktest: full login with 802.11r extras, hourly key changes, replays and forgeries."""
import hashlib, hmac, os, subprocess, sys
# --- AES-128 and RFC 3394 key wrap
S = [0]*256; p = q = 1
while True:
    p = p ^ ((p << 1) & 255) ^ (0x1b if p & 128 else 0); q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 255; q ^= 9 if q & 128 else 0
    x = q ^ (q << 1 | q >> 7) ^ (q << 2 | q >> 6) ^ (q << 3 | q >> 5) ^ (q << 4 | q >> 4); S[p] = (x ^ 0x63) & 255
    if p == 1: break
S[0] = 0x63; xt = lambda a: ((a << 1) ^ (0x1b if a & 128 else 0)) & 255
def aes(key, b):
    w = [list(key[i:i+4]) for i in range(0, 16, 4)]; r = 1
    for i in range(4, 44):
        t = w[i-1][:]
        if i % 4 == 0: t = [S[c] for c in t[1:] + t[:1]]; t[0] ^= r; r = xt(r)
        w.append([a ^ c for a, c in zip(w[i-4], t)])
    k = [sum(w[4*i:4*i+4], []) for i in range(11)]; s = [a ^ c for a, c in zip(b, k[0])]
    for n in range(1, 11):
        s = [S[s[(i + 4*(i % 4)) % 16]] for i in range(16)]
        if n < 10:
            s = sum(([xt(c[0]) ^ xt(c[1]) ^ c[1] ^ c[2] ^ c[3], c[0] ^ xt(c[1]) ^ xt(c[2]) ^ c[2] ^ c[3], c[0] ^ c[1] ^ xt(c[2]) ^ xt(c[3]) ^ c[3], xt(c[0]) ^ c[0] ^ c[1] ^ c[2] ^ xt(c[3])]
                     for c in (s[i:i+4] for i in range(0, 16, 4))), [])
        s = [a ^ c for a, c in zip(s, k[n])]
    return bytes(s)
assert aes(bytes(range(16)), bytes.fromhex("00112233445566778899aabbccddeeff")).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"
def wrap(kek, d):
    a = b"\xa6"*8; r = [d[i:i+8] for i in range(0, len(d), 8)]
    for j in range(6):
        for i in range(len(r)):
            b = aes(kek, a + r[i]); a = (int.from_bytes(b[:8], "big") ^ (len(r)*j + i + 1)).to_bytes(8, "big"); r[i] = b[8:]
    return a + b"".join(r)
assert wrap(bytes(range(16)), bytes.fromhex("00112233445566778899AABBCCDDEEFF")).hex().upper() == "1FA68B0A8112B447AEF34BD8FB5A7B829D3E862371D2CFE5"

SSID, PASS, ME, AP = "login-test", "made-up-test-password", bytes.fromhex("02000000aa51"), bytes.fromhex("020000aabb82")
P = subprocess.Popen(sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
def do(line):
    P.stdin.write(line + "\n"); P.stdin.flush(); r = []
    while (l := P.stdout.readline().rstrip("\n")) != "END":
        if not l and P.poll() is not None: sys.exit(f"FAIL: driver code crashed ({P.returncode}) after {line[:40]}")
        if l and not l.startswith("LOG"): r.append(l.split(" "))
        elif "-v" in os.environ.get("V", ""): print("   ", l)
    return r
fails = 0
def check(name, ok):
    global fails; print("ok  " if ok else "FAIL", name); fails += not ok
class Ap:
    def __init__(s): s.rc = 0; s.an = os.urandom(32); s.pmk = hashlib.pbkdf2_hmac("sha1", PASS.encode(), SSID.encode(), 4096, 32); s.ptk = None
    def msg(s, info, nonce=bytes(32), data=b"", bump=1, spoil=False):
        s.rc += bump
        k = b"\x02" + info.to_bytes(2, "big") + b"\0\x10" + s.rc.to_bytes(8, "big") + nonce + bytes(16 + 8 + 8)
        e = lambda mic: (lambda b: b"\2\3" + len(b).to_bytes(2, "big") + b)(k + mic + len(data).to_bytes(2, "big") + data)
        mic = hmac.new(s.ptk[:16], e(bytes(16)), "sha1").digest()[:16] if info & 0x100 else bytes(16)
        return do("RX " + (ME + AP + b"\x88\x8e" + e(b"\x11"*16 if spoil else mic)).hex())
    def tx(s, r):       # the reply's fields, with the integrity check verified
        t = [bytes.fromhex(x[3]) for x in r if x[0] == "TX"]
        if len(t) != 1: return None
        f = t[0]; e = f[14:]; info = int.from_bytes(e[5:7], "big")
        if s.ptk is None:
            sn = e[17:49]; d = min(AP, ME) + max(AP, ME) + min(s.an, sn) + max(s.an, sn)
            s.ptk = b"".join(hmac.new(s.pmk, b"Pairwise key expansion\0" + d + bytes([i]), "sha1").digest() for i in range(4))[:48]
        z = bytearray(e); z[81:97] = bytes(16)
        return dict(info=info, ok=hmac.new(s.ptk[:16], bytes(z), "sha1").digest()[:16] == e[81:97] and f[:6] == AP and f[6:12] == ME and e[9:17] == s.rc.to_bytes(8, "big"))
    def seal(s, d):
        if len(d) % 8 or len(d) < 16: d += b"\xdd"; d += bytes(-len(d) % 8)
        return wrap(s.ptk[16:32], d)
RSN = bytes.fromhex("30180100000fac040100000fac040200000fac02000fac040c00"); MD = bytes.fromhex("3603ab1201")
kde = lambda i, k: b"\xdd" + bytes([6 + len(k)]) + bytes.fromhex("000fac01") + bytes([i, 0]) + k
igtk = b"\xdd\x1c" + bytes.fromhex("000fac09") + bytes([4, 0]) + bytes(6) + bytes(range(16))
keys = lambda r: [(x[0], int(x[1]), x[3]) for x in r if x[0].endswith("KEY")]
def login(a, name, gtk, extra=MD):
    do("JOINED"); m2 = a.tx(a.msg(0x008a, a.an)); check(f"{name}: message 2 correct", m2 and m2["ok"] and m2["info"] == 0x010a)
    r = a.msg(0x13ca, a.an, a.seal(RSN + extra + kde(1, gtk))); m4 = a.tx(r); check(f"{name}: message 4 correct", m4 and m4["ok"])
    check(f"{name}: both keys set, link opened", sorted(keys(r)) == sorted([("GROUPKEY", 1, gtk.hex()), ("PAIRKEY", keys(r)[-1][1] if keys(r) else 0, a.ptk[32:48].hex())]) and any(x[0] == "PORT" and x[1] == "1" for x in r))
def rekey(a, name, i, gtk, extra=b"", new=True):
    r = a.msg(0x1382, data=a.seal(kde(i, gtk) + extra)); m = a.tx(r)
    check(f"{name}: confirmed to the access point", m and m["ok"] and m["info"] & 0x0308 == 0x0300)
    check(f"{name}: " + ("new key set once" if new else "key not set again"), keys(r) == ([("GROUPKEY", i, gtk.hex())] if new else []))
do(f"SETUP {SSID} {PASS} {ME.hex()} {AP.hex()}")
R = lambda: os.urandom(16)
a = Ap(); g = R(); login(a, "login, access point with roaming", g)
r = a.msg(0x13ca, a.an, a.seal(RSN + MD + kde(1, g))); check("message 3 repeated (KRACK): no key set again", keys(r) == [])
for h in range(1, 6): g = R(); rekey(a, f"hourly key change {h}", 1 + h % 2, g)
rekey(a, "same key announced again (KRACK)", 2, g, new=False)
r = a.msg(0x1382, data=a.seal(kde(1, R())), bump=0); check("old message replayed: ignored", not keys(r) and not a.tx(r))
r = a.msg(0x1382, data=a.seal(kde(1, R())), spoil=True); check("forged message: ignored", not keys(r) and not a.tx(r))
rekey(a, "key change with an extra key (802.11w)", 1, R(), extra=igtk)
b = R()*20; r = a.msg(0x1382, data=a.seal(kde(1, R()) + b[:200])); check("oversized message: ignored, no crash", not keys(r))
rekey(a, "key change after all that", 2, R())
a = Ap(); login(a, "login again", R()); a = Ap(); login(a, "login, plain access point", R(), extra=b"")
print("ALL OK" if not fails else f"{fails} FAILED"); sys.exit(bool(fails))
