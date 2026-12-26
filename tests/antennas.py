#!/usr/bin/env python3
"""Live signal of each antenna of both radios, to find out which antenna is which: wrap one in aluminium foil and see which line drops.
usage: tests/antennas.py      The first seconds, untouched, are the reference.  Ends after 5 minutes or with Ctrl-C.  (environment: ROUTER, ROUTER_SSH as for long-run.py)
The 2.4 GHz radio is switched on for listening only, not in the bridge, and off again at the end."""
import os, shlex, subprocess, sys
H = os.environ.get("ROUTER", "192.168.168.2"); ssh = shlex.split(os.environ["ROUTER_SSH"]) + [H] if os.environ.get("ROUTER_SSH") else ["ssh", "root@" + H]
R = r'''trap "" PIPE HUP; brctl show | grep -q wlan1 && { echo busy; exit; }; ifconfig wlan1 up; i=0
r() { sed -n "s/^ *rssi: *\([0-9]*\) (\([0-9]*\) \([0-9]*\)).*/\1 \2 \3/p" /proc/$1/sta_info | sed 1q; }
while [ $i -lt 300 ]; do a=`r wlan0`; b=`r wlan1`; echo "${a:-0 0 0} ${b:-0 0 0}" 2>/dev/null || break; sleep 1; i=$((i+1)); done
brctl show | grep -q wlan1 || ifconfig wlan1 down'''
N = ("5 GHz   A", "5 GHz   B", "2.4 GHz A", "2.4 GHz B")
# The driver averages each antenna over the packets received, starting at 0.  On the idle 2.4 GHz radio that can take minutes, so each radio
# gets its own reference, taken once its better antenna is near the overall signal
first, ref, s, live = {0: [], 1: []}, {}, {}, sys.stdout.isatty()
ping = subprocess.Popen(["ping", "-i", ".1", "-q", "-w", "320", H], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # packets for the 5 GHz radio to measure
p = subprocess.Popen(["cat"] if "--stdin" in sys.argv else ssh + [R], stdout=subprocess.PIPE, text=True)
try:
    for l in p.stdout:
        if l.startswith("busy"): print("The router is using 2.4 GHz for its connection right now. Try again later."); break
        v = [int(x) for x in l.split() if x.isdigit()]
        if len(v) != 6: continue
        out = []
        for r in (0, 1):
            all_, *ab = v[3 * r:3 * r + 3]
            if r not in ref and all_ and max(ab) >= .8 * all_: first[r].append(ab)
            if r not in ref and len(first[r]) >= 6: ref[r] = s[r] = [sum(x[k] for x in first[r][-6:]) / 6 for k in (0, 1)]
            if r in ref: s[r] = [a * .5 + b * .5 for a, b in zip(s[r], ab)]
            for k in (0, 1):
                if r in ref: a, b = s[r][k], ref[r][k]; out.append(f"{N[2 * r + k]:22}  {a:3.0f}  {a - b:+4.0f}  {'#' * int(a / 1.5):42}{' <== THIS ONE' if a - b <= -8 else ''}")
                elif r == 0: out.append(f"{N[k]:22}  taking the reference, do not touch the router yet ...")
                else: out.append(f"{N[2 + k]:22}  " + (f"connected, overall signal {all_}; single antenna not measured yet" if all_ else "connecting ..."))
        print("\033[H\033[2J" if live else "", "Wrap ONE antenna in foil, wait 10 seconds, read the marked line, take the foil off. Ctrl-C ends.\n", *out, sep="\n", flush=True)
except KeyboardInterrupt: print("\nended")
finally: p.terminate(); ping.terminate()
