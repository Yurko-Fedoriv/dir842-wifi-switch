#!/usr/bin/env python3
"""Leave the router under regular load for hours and write down everything that goes wrong.  Runs on a computer behind the router.
usage: tests/long-run.py HOURS LOGFILE   (environment: ROUTER_SSH = command that takes HOST COMMAND, default ssh as root;
MINUTES_LOAD = minutes between bursts, default 10)
Each second a ping to the home gateway and to the internet; every 2 minutes the router's state; every 10 minutes 3 s of full speed each way;
every hour a 130 MB download compared with its published SHA-256 (not stored).  Ends early if the router restarted or is gone for 5 minutes,
so that somebody can look at it."""
import hashlib, os, random, re, shlex, socket, statistics, subprocess, sys, threading, time, urllib.request
here = os.path.dirname(os.path.abspath(__file__)); hours, log = float(sys.argv[1]), open(sys.argv[2], "a", buffering=1)
ssh = os.environ.get("ROUTER_SSH"); every = float(os.environ.get("MINUTES_LOAD", 10)) * 60
src = open(here + "/speed-device.py").read(); B = (lambda h: (h.rsplit(":", 1)[0], int(h.rsplit(":", 1)[1])) if ":" in h else sys.exit("set SPEED_HOST=host:port, a speed test server that offers /download?size=N and /upload"))(os.environ.get("SPEED_HOST", "")); secs = 3.0; pace = 0; host = None
exec(src[src.index("def run("):src.index("o = []")])
K = "https://cdn.kernel.org/pub/linux/kernel/v6.x/"; F = "linux-6.6.tar.xz"
def say(*a): print(time.strftime("%d %H:%M:%S"), *a, file=log)
def via():  # gateway and network card this computer uses now
    m = re.search(r"default via (\S+) dev (\S+)", subprocess.run(["ip", "route"], capture_output=True, text=True).stdout); return m.groups() if m else (None, None)
gw, card = via(); H = "192.168.50.1" if gw == "192.168.50.1" else os.environ.get("ROUTER", "192.168.168.2")
def router(cmd):
    a = shlex.split(ssh) + [H, cmd] if ssh else ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "root@" + H, cmd]
    try: return subprocess.run(a, capture_output=True, text=True, timeout=25, stdin=subprocess.DEVNULL).stdout
    except subprocess.TimeoutExpired: return ""
STATE = r"""cut -d. -f1 /proc/uptime; I=/proc/wlan0/sta_info; sed -n 's/^ *hwaddr: *//p;s/^ *rssi: *\([0-9]*\).*/\1/p' $I | sed 2q; sed -n 's/.*fw_report:.*sent \([0-9]*\) failed \([0-9]*\)/\1 \2/p;s/^ *current_tx_rate: *//p' $I
sed -n 's/^MemFree: *\([0-9]*\).*/\1/p' /proc/meminfo; wc -l < /var/log/wlan-keep; ls /flash/crash.log 2>/dev/null | wc -l"""
end = time.time() + hours * 3600; stop = threading.Event(); busy = [0.0, 0.0]; lost = {}; count = {}; worst = {}
def pinger(name, addr):  # own process per target; a missing number is a lost ping
    p = subprocess.Popen(["ping", "-n", "-O", "-i", "1", "-W", "1", addr], stdout=subprocess.PIPE, text=True); lost[name] = []; count[name] = 0; gap = 0
    for l in p.stdout:
        if stop.is_set(): break
        if " bytes from " in l:
            count[name] += 1
            if gap >= 2: say(f"{name}: no answer for {gap} s"); worst[name] = max(worst.get(name, 0), gap)
            gap = 0
        elif "no answer yet" in l or "nreachable" in l: count[name] += 1; gap += 1; lost[name].append((time.time(), busy[0] <= time.time() - 1 <= busy[1] + 2))
    p.kill()
def load():
    global host
    busy[0] = time.time(); busy[1] = busy[0] + 15
    try:
        host = socket.gethostbyname(B[0]); d = run(False); u = run(True)
    except OSError as e: say("load: no name lookup", e); d = u = 0
    busy[1] = time.time(); return d, u
def integrity(want):
    busy[0] = time.time(); busy[1] = busy[0] + 120; h = hashlib.sha256(); n = 0; t = time.time()
    try:
        with urllib.request.urlopen(K + F, timeout=20) as r:
            while b := r.read(1 << 20): h.update(b); n += len(b)
        ok = h.hexdigest() == want
    except Exception as e: say("download broke off:", repr(e)); ok = False	# a cut connection is not always an OSError
    busy[1] = time.time(); say(f"download {n / 1e6:.0f} MB in {time.time() - t:.0f} s: {'content correct' if ok else 'WRONG OR INCOMPLETE'}"); return ok
want = next(l.split()[0] for l in urllib.request.urlopen(K + "sha256sums.asc", timeout=20).read().decode().splitlines() if l.endswith("  " + F))
say(f"start: {hours} h, router {H}, gateway {gw} on {card}")
T = [threading.Thread(target=pinger, args=a, daemon=True) for a in (("home gateway", os.environ.get("GATEWAY", gw)), ("internet", "1.1.1.1"))]; [t.start() for t in T]
D, U, S, bad, first, prev, silent, why = [], [], [], 0, None, None, 0, "time is up"; nl = time.time() + 20; ni = time.time() + 60; ns = time.time()
while time.time() < end:
    if time.time() >= ns:
        ns += 120; r = router(STATE).split("\n"); g = via()
        if len(r) < 8 or not r[0].isdigit():
            silent += 1; say("router gives no answer", "" if g == (gw, card) else f"(this computer now uses {g})")
            if silent >= 3 and g == (gw, card): why = "ROUTER GONE FOR 5 MINUTES"; break
        else:
            silent = 0; up, ap, sig, rate, rep, mem, ev, crash = [x.strip() for x in r[:8]]; s, f = map(int, rep.split()) if len(rep.split()) == 2 else (0, 0)
            if not sig.isdigit(): rate, rep = "?", "?"
            cur = dict(up=int(up), ap=ap, sig=sig, mem=int(mem or 0), ev=ev, sent=s, failed=f, crash=crash); first = first or cur; S.append(cur)
            say(f"up {up} s, {ap} signal {sig}, rate {rate}, sent {s} failed {f}, free {mem} KB, events {ev}")
            if prev:
                if cur["up"] < prev["up"]: why = "ROUTER RESTARTED"; break
                if cur["ap"] != prev["ap"]: say("ACCESS POINT CHANGED")
                if cur["ev"] != prev["ev"]: say("new events:", router("tail -n 4 /var/log/wlan-keep").replace("\n", " | "))
            prev = cur
    if time.time() >= ni: ni += 3600; bad += not integrity(want)
    if time.time() >= nl:
        nl += every; d, u = load(); D.append(d); U.append(u); say(f"load: {d:.0f} down {u:.0f} up")
    time.sleep(.5)
stop.set(); time.sleep(1.5); say("END:", why)
q = lambda v: f"{min(v):.0f}-{max(v):.0f}, median {statistics.median(v):.0f}, under 150: {sum(x < 150 for x in v)}" if v else "none"
say(f"down {q(D)} ({len(D)} bursts); up {q(U)}; bad downloads {bad}")
for n in count: say(f"{n}: {count[n]} pings, lost {len(lost[n])}, of these outside load {sum(not b for _, b in lost[n])}, longest gap {worst.get(n, 0)} s")
if first and prev: say(f"router up {first['up']} -> {prev['up']} s, free memory {first['mem']} -> {prev['mem']} KB (lowest {min(x['mem'] for x in S)}), packets sent {prev['sent'] - first['sent']}, failed {prev['failed'] - first['failed']}, events {first['ev']} -> {prev['ev']}, crash log {prev['crash']}")
sys.exit(why != "time is up")
