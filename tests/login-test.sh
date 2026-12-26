#!/bin/bash
# Run the Wi-Fi driver's own login code, compiled for the router, against a pretend access point.  usage: tests/login-test.sh [TREE]
set -euo pipefail
cd "$(dirname "$0")/.."; T=${1:-build/client}; D=drivers/net/wireless/rtl8192cd; W=$T/sdk/rtl819x/linux-2.6.30/$D
trap 'rm -f $W/psktest.* $W/.psktest.* $T/t_main.c' EXIT; cp tests/login/psktest.c "$W/"; cp tests/login/t_main.c "$T/"
tools/krun.sh "$T" sh -euc "make $D/psktest.o > /tmp/log 2>&1 || { grep error /tmp/log | head -20; exit 1; }
  mips-linux-gcc -Os -w -static -mno-abicalls -G0 -o /oemac/psktest /oemac/t_main.c $D/psktest.o $D/1x_kmsm_aes.o $D/1x_kmsm_hmac.o $D/1x_md5c.o $D/1x_rc4.o 2>&1 | grep -vi 'warning\|abicalls' | head -20 || true"
docker run --rm --network none -e V="${V:-}" -v "$PWD:/w:ro" dir842-build python3 -I /w/tests/login/ap.py qemu-mips-static "/w/$T/psktest"
