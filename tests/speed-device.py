#!/usr/bin/env python3
"""A simulated device on the test cable that measures speed against a Speedtest server.  args: NAME ROUNDS SECS [down|up|both] [MBIT: hold this speed]  (address part from wired-device.py)"""
import os, re, sys
src = open("/t.py").read(); exec(src[:src.index('say("ping gateway:"')])
import threading
rounds, secs = int(sys.argv[2]), float(sys.argv[3]); only = sys.argv[4] if len(sys.argv) > 4 else ""; pace = float(sys.argv[5]) * 125000 if len(sys.argv) > 5 else 0; B = (lambda h: (h.rsplit(":", 1)[0], int(h.rsplit(":", 1)[1])) if ":" in h else sys.exit("set SPEED_HOST=host:port, a speed test server that offers /download?size=N and /upload"))(os.environ.get("SPEED_HOST", "")); u.settimeout(2)
q = random.randbytes(2) + b"\1\0\0\1\0\0\0\0\0\0" + b"".join(bytes([len(x)]) + x.encode() for x in B[0].split(".")) + b"\0\0\1\0\1"
host = None
for _ in range(5):
    try: u.sendto(q, (dns, 53)); host = socket.inet_ntoa(u.recv(1500)[-4:]); break
    except OSError: pass
if not host: say("no name lookup"); sys.exit(1)
def run(up, n=6):
    cnt = [0] * n; begin = time.time(); allb = [0] * n; chunk = 16384 if pace else 65536; t0 = time.time() + 1.5; stop = t0 + secs; z = bytes(1 << 16); SZ = 40000000
    def w(i):
        while time.time() < stop:
            try:
                s = socket.create_connection((host, B[1]), 4); s.settimeout(4); r = random.randbytes(4).hex(); left = SZ
                s.sendall((f"POST /upload?nocache={r} HTTP/1.1\r\nHost: {B[0]}:{B[1]}\r\nUser-Agent: speed-check\r\nAccept: */*\r\nContent-Type: application/octet-stream\r\nContent-Length: {SZ}\r\n\r\n" if up else
                           f"GET /download?nocache={r}&size={SZ} HTTP/1.1\r\nHost: {B[0]}:{B[1]}\r\nUser-Agent: speed-check\r\nAccept: */*\r\nConnection: close\r\n\r\n").encode())
                while time.time() < stop:
                    if up:
                        if left <= 0: s.recv(4096); break
                        k = s.send(z[:min(left, chunk)]); left -= k
                    else:
                        k = len(s.recv(chunk if pace else 1 << 18))
                        if not k: break
                    if time.time() > t0: cnt[i] += k
                    allb[i] += k
                    if pace:
                        w8 = allb[i] / (pace / n) - (time.time() - begin)
                        if w8 > 0: time.sleep(w8)
                        elif w8 < -.2: allb[i] = (time.time() - begin) * pace / n
                s.close()
            except OSError: time.sleep(.1)
    T = [threading.Thread(target=w, args=(i,)) for i in range(n)]; [t.start() for t in T]; [t.join() for t in T]
    return sum(cnt) * 8 / 1e6 / secs
o = []
for _ in range(rounds): o.append((0 if only == "up" else run(False), 0 if only == "down" else run(True)))
say(f"{ip:15}" + ("" if only == "up" else " down " + " ".join(f"{a:4.0f}" for a, b in o)) + ("" if only == "down" else "   up " + " ".join(f"{b:4.0f}" for a, b in o)) + "  Mbit/s")
