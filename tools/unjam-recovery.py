#!/usr/bin/env python3
"""Send one bare TCP ACK to free the bootloader's single-session web server.

Needed when a client closed early (e.g. a port scan): the server answers with a FIN lacking the ACK flag, Linux
ignores it, and the server waits forever.  usage: unjam-recovery.py SRC_IP SRC_PORT [DST_IP]   (needs CAP_NET_RAW)
"""
import socket, struct, sys
src, port, dst = sys.argv[1], int(sys.argv[2]), (sys.argv[3:] or ["192.168.0.1"])[0]
tcp = struct.pack(">HHIIBBHHH", port, 80, 1, 1, 5 << 4, 0x10, 2048, 0, 0)
b = socket.inet_aton(src) + socket.inet_aton(dst) + struct.pack(">BBH", 0, 6, len(tcp)) + tcp
s = sum(struct.unpack(f">{len(b)//2}H", b)); s = (s & 0xFFFF) + (s >> 16); s = ~((s & 0xFFFF) + (s >> 16)) & 0xFFFF
k = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_TCP); k.bind((src, 0))
k.sendto(tcp[:16] + struct.pack(">H", s) + tcp[18:], (dst, 0)); print("sent")
