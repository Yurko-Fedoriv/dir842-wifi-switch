#!/bin/bash
# How busy is the router's 5 GHz channel?  Share of 200 ms windows with something on the air, about one window per second.  For the surroundings only: stop your
# own traffic first.  usage: tests/channel-busy.sh [WINDOWS]   (environment: ROUTER, ROUTER_SSH = command that takes HOST COMMAND)
# Uses a measuring unit of the RTL8812 that the driver leaves alone: 0x990 window in 4 us, 0x994 bit 0 start, 0xfa4 bit 16 ready and bits 0-15 busy time.
N=${1:-25}; H=${ROUTER:-192.168.168.2}
${ROUTER_SSH:-ssh -o BatchMode=yes} $([ -n "$ROUTER_SSH" ] && echo $H || echo root@$H) 'r() { iwpriv wlan0 read_reg dw,$1 | sed "s/^.*://"; }; w() { iwpriv wlan0 write_reg dw,$1,$2 >/dev/null; }
	w 990 2710c350; i=0; while [ $i -lt '$N' ]; do w 994 ffff0100; w 994 ffff0101; sleep 1; r fa4; i=$((i+1)); done; w 994 ffff0100; w 990 27100000' |
awk '$2 % 2 { v = ($3 * 256 + $4) / 500; s = s sprintf(" %.0f", v); n++; if (v > 25) b++ } END { if (!n) { print "no measurement"; exit 1 }
	printf "busy, %%:%s\n%d of %d windows more than a quarter busy\n", s, b, n }'
