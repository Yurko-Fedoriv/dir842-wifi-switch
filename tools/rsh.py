#!/usr/bin/env python3
"""Run one shell command on the router over telnet, with a hard deadline.
usage: rsh.py [-t SECONDS] [-H HOST] COMMAND        exit status is the remote one (124 on timeout)"""
import argparse, re, select, socket, sys, time


def run(cmd, host="192.168.168.2", port=23, timeout=20.0):
    end = time.monotonic() + timeout
    s = socket.create_connection((host, port), timeout=min(4, timeout))
    buf, tag = b"", "Z%dZ" % (time.time_ns() % 10**9)

    def pump(until):
        nonlocal buf
        while not re.search(until, buf):
            left = end - time.monotonic()
            if left <= 0 or not select.select([s], [], [], left)[0]:
                return False
            d = s.recv(65536)
            if not d:
                return False
            out, i = b"", 0
            while i < len(d):                       # refuse every telnet option
                if d[i] == 255 and i + 2 < len(d) and d[i + 1] in (251, 252, 253, 254):
                    if d[i + 1] in (251, 253):
                        s.sendall(bytes([255, 254 if d[i + 1] == 251 else 252, d[i + 2]]))
                    i += 3
                else:
                    out += d[i:i + 1]; i += 1
            buf += out
        return True

    pump(rb"[#$] $")
    buf = b""
    # split the markers so the echoed command line does not match them
    s.sendall(f"echo {tag[:4]}''{tag[4:]}B; ( {cmd}\n); echo {tag[:4]}''{tag[4:]}E$?\n".encode())
    ok = pump(tag.encode() + rb"E(\d+)")
    try:                                            # log out, or the session keeps one of the router's few terminals
        s.sendall(b"exit\n" if ok else b"\x03\nexit\n")
        s.settimeout(2)
        while s.recv(65536):
            pass
    except OSError:
        pass
    s.close()
    t = buf.decode("utf-8", "replace").replace("\r", "")
    t = t.split(tag + "B\n", 1)[-1]
    m = re.search(tag + r"E(\d+)", t)
    t = re.sub(r"^(> )+", "", t[:m.start()] if m else t)
    return (int(m.group(1)) if ok and m else 124), t


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("-t", type=float, default=20); a.add_argument("-H", default="192.168.168.2"); a.add_argument("cmd")
    o = a.parse_args()
    try:
        rc, out = run(o.cmd, o.H, timeout=o.t)
    except OSError as e:
        sys.exit(f"connect failed: {e}")
    sys.stdout.write(out); sys.exit(rc)
