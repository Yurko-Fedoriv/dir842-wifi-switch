#!/usr/bin/env python3
"""How much of the router's processor is left over at a held speed.  Runs on a computer behind the router.
usage: tests/cpu-spare.py down|up MBIT...   (0 = as fast as it goes; environment: ROUTER, ROUTER_SSH as for long-run.py; TREE, default build/client)"""
import os, random, shlex, socket, subprocess, sys, threading, time
here = os.path.dirname(os.path.abspath(__file__)); H = os.environ.get("ROUTER", "192.168.168.2"); T = os.environ.get("TREE", "build/client"); os.chdir(here + "/..")
ssh = shlex.split(os.environ.get("ROUTER_SSH", "")); src = open(here + "/speed-device.py").read(); B = (lambda h: (h.rsplit(":", 1)[0], int(h.rsplit(":", 1)[1])) if ":" in h else sys.exit("set SPEED_HOST=host:port, a speed test server that offers /download?size=N and /upload"))(os.environ.get("SPEED_HOST", "")); secs = 9.0; pace = 0
exec(src[src.index("def run("):src.index("o = []")]); host = socket.gethostbyname(B[0])
def router(cmd, inp=None):
    a = ssh + [H, cmd] if ssh else ["ssh", "-o", "BatchMode=yes", "root@" + H, cmd]
    return subprocess.run(a, input=inp, capture_output=True, timeout=20).stdout.decode()
subprocess.run(["cp", "tests/cpu-gauge.c", T], check=True)
subprocess.run(["tools/krun.sh", T, "sh", "-euc", "cd /oemac; mips-linux-gcc -std=gnu99 -Os -Wall -Werror -o cpu-gauge cpu-gauge.c; mips-linux-strip cpu-gauge"], check=True)
try:
    router("cat > /var/gauge && chmod +x /var/gauge", open(T + "/cpu-gauge", "rb").read())
    # the log runs on the router: at full speed a login takes too long to read the count at a given moment
    router('/var/gauge >/dev/null 2>&1 & echo $! > /var/gauge.pid; (i=0; while [ $i -lt 300 ]; do echo "$(cut -d" " -f1 /proc/uptime) $(cat /var/spin)"; sleep 1; i=$((i+1)); done) > /var/spinlog 2>/dev/null & echo $! >> /var/gauge.pid')
    up = lambda: float(router('cut -d" " -f1 /proc/uptime'))
    time.sleep(1); a = up(); time.sleep(5); W = [("idle", a, up(), 0)]
    for m in sys.argv[2:]:
        pace = float(m) * 125000; a = up(); v = run(sys.argv[1] == "up"); W.append((m, a, up(), v))
    L = [tuple(map(float, l.split())) for l in router("cat /var/spinlog").splitlines() if len(l.split()) == 2]
finally:
    router("for p in $(cat /var/gauge.pid); do kill $p; done; rm -f /var/gauge /var/gauge.pid /var/spin /var/spinlog")
def rate(a, b): q = [x for x in L if a <= x[0] <= b]; return (q[-1][1] - q[0][1]) / (q[-1][0] - q[0][0])
idle = rate(*W[0][1:3])
for m, a, b, v in W[1:]: print(f"{sys.argv[1]}, held {m}: {v:.0f} Mbit/s, {100 * rate(a + 3, b - 1.2) / idle:.0f}% of the processor left over")
