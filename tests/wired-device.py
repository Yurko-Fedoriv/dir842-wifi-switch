#!/usr/bin/env python3
"""Pretend to be a device plugged into the router: get an address by DHCP, then test gateway, internet and speed.
Runs in a container on a macvlan of the test cable (see wired-devices.sh), so this computer's own network is not involved."""
import fcntl, os, random, select, socket, struct, sys, time
IF = b"eth0"; NAME = sys.argv[1]; SECS = float(sys.argv[2]) if len(sys.argv) > 2 else 8; HOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 0
u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
say = lambda *a: print(f"{time.strftime('%T')} {NAME}:", *a, flush=True)
def ifset(req, ip): fcntl.ioctl(u, req, struct.pack("16sH2s4s8x", IF, socket.AF_INET, b"\0\0", socket.inet_aton(ip)))
def up(): fcntl.ioctl(u, 0x8914, struct.pack("16sH14x", IF, 0x1043))
def gw(ip):
    sa = lambda a: struct.pack("H2s4s8x", socket.AF_INET, b"\0\0", socket.inet_aton(a))
    fcntl.ioctl(u, 0x890B, struct.pack("L16s16s16sHhL", 0, sa("0.0.0.0"), sa(ip), sa("0.0.0.0"), 3, 0, 0) + b"\0" * 56)
def csum(b):
    s = sum(struct.unpack(f"!{len(b)//2}H", b + b"\0" * (len(b) % 2) if len(b) % 2 == 0 else b + b"\0")) if len(b) % 2 == 0 else csum0(b + b"\0")
    s = (s >> 16) + (s & 0xffff); return ~(s + (s >> 16)) & 0xffff
def csum0(b): return sum(struct.unpack(f"!{len(b)//2}H", b))
up(); mac = open("/sys/class/net/eth0/address").read().strip(); hw = bytes.fromhex(mac.replace(":", ""))
p = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0800)); p.bind(("eth0", 0)); xid = random.randbytes(4)
def send(opts):
    b = b"\1\1\6\0" + xid + bytes(20) + hw + bytes(202) + b"\x63\x82\x53\x63" + opts + b"\xff"      # broadcast flag not set, like most devices
    udp = struct.pack("!HHHH", 68, 67, 8 + len(b), 0) + b
    h = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(udp), 1, 0, 64, 17, 0, bytes(4), b"\xff" * 4)
    h = h[:10] + struct.pack("!H", csum(h)) + h[12:]
    p.send(b"\xff" * 6 + hw + b"\x08\0" + h + udp)
def wait(kind, secs):
    end = time.time() + secs
    while (left := end - time.time()) > 0:
        if not select.select([p], [], [], left)[0]: break
        f = p.recv(2000)
        if len(f) < 290 or f[23] != 17 or f[34:38] != b"\0\x43\0\x44" or f[46:50] != xid: continue
        o, i, d = f[282:], 0, {}
        while i < len(o) and o[i] != 255:
            if o[i]: d[o[i]] = o[i+2:i+2+o[i+1]]; i += 2 + o[i+1]
            else: i += 1
        if d.get(53) == bytes([kind]): return socket.inet_ntoa(f[58:62]), d
    return None
t0 = time.time(); r = None
for _ in range(6):
    send(b"\x35\1\1\x37\3\1\3\6"); r = wait(2, 2)
    if r:
        ip, d = r; send(b"\x35\1\3\x32\4" + socket.inet_aton(ip) + b"\x36\4" + d[54] + b"\x37\3\1\3\6"); r = wait(5, 3)
    if r: break
if not r: say("NO ADDRESS"); sys.exit(1)
ip, d = r; router = socket.inet_ntoa(d[3][:4]); dns = socket.inet_ntoa(d[6][:4]); ifset(0x8916, ip); ifset(0x891C, socket.inet_ntoa(d[1])); up(); gw(router)
say(f"hardware address {mac} got {ip} in {time.time()-t0:.1f} s, gateway {router}, dns {dns}")
def ping(dst, n=10, size=1400, gap=0.05):
    s = socket.socket(socket.AF_INET, socket.SOCK_RAW, 1); ok = []; ident = os.getpid() & 0xffff
    for q in range(n):
        b = struct.pack("!BBHHH", 8, 0, 0, ident, q) + bytes(size); b = b[:2] + struct.pack("!H", csum(b)) + b[4:]; t = time.time(); s.sendto(b, (dst, 0))
        while (left := t + 1 - time.time()) > 0 and select.select([s], [], [], left)[0]:
            a = s.recv(2000)
            if a[20] == 0 and a[24:28] == struct.pack("!HH", ident, q): ok.append((time.time() - t) * 1000); break
        time.sleep(gap)
    ok.sort(); return f"{len(ok)}/{n} answered" + (f", median {ok[len(ok)//2]:.1f} ms, worst {ok[-1]:.1f} ms" if ok else "")
say("ping gateway:", ping(router, 40)); say("ping 1.1.1.1:", ping("1.1.1.1", 20))
q = random.randbytes(2) + b"\1\0\0\1\0\0\0\0\0\0\x05speed\x0acloudflare\x03com\0\0\1\0\1"; u.settimeout(3); host = None
try: u.sendto(q, (dns, 53)); a = u.recv(1500); host = socket.inet_ntoa(a[-4:]); say("name lookup ok")
except OSError as e: say("name lookup FAILED", e)
if host and SECS:
    def flow():
        s = socket.create_connection((host, 80), 5); s.sendall(b"GET /__down?bytes=90000000 HTTP/1.1\r\nHost: speed.cloudflare.com\r\nUser-Agent: test\r\nConnection: close\r\n\r\n"); s.setblocking(False); return s
    ss = [flow() for _ in range(4)]; n = 0; t = time.time(); first = None
    while time.time() - t < SECS and ss:
        for s in select.select(ss, [], [], 1)[0]:
            b = s.recv(1 << 18)
            if not b: ss.remove(s); continue
            if first is None: first = b[:40]
            n += len(b)
    say(f"internet download: {n*8/1e6/(time.time()-t):.0f} Mbit/s ({n/1e6:.0f} MB in {time.time()-t:.1f} s) {first[:15] if n < 1e5 and first else ''}")
time.sleep(HOLD)
