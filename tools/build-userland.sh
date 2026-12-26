#!/bin/bash
# Build BusyBox (vendor source, more applets) and Dropbear for the router.  Output: TREE/busybox/busybox, TREE/dropbear/dropbearmulti
set -euo pipefail
cd "$(dirname "$0")/.."; T=${1:-build/client}
V=vendor/gpl-revb/x/DIR842B1_GPL202b01_FOSS/src/oemac/rtl819x-SDK-v3.4.5.1/rtl819x/users/busybox-1.13
rsync -a "$V/" "$T/busybox/"; cp overlay-src/busybox.config "$T/busybox/.config"
[ -d vendor/dropbear/src ] || git clone -q --depth 1 --branch DROPBEAR_2022.83 https://github.com/mkj/dropbear vendor/dropbear/src
rsync -a --exclude .git vendor/dropbear/src/ "$T/dropbear/"; cp overlay-src/dropbear-localoptions.h "$T/dropbear/localoptions.h"
( yes "" | DIR842_WORKDIR=/oemac/busybox tools/krun.sh "$T" make 'HOSTCC=gcc -fcommon -std=gnu89 -w' oldconfig || true ) > "$T/busybox.log" 2>&1
DIR842_WORKDIR=/oemac/busybox tools/krun.sh "$T" make -j12 'HOSTCC=gcc -fcommon -std=gnu89 -w' CROSS_COMPILE=mips-linux- >> "$T/busybox.log" 2>&1
DIR842_WORKDIR=/oemac/dropbear tools/krun.sh "$T" sh -euc '
  [ -f Makefile ] || ./configure --host=mips-linux --disable-zlib --disable-lastlog --disable-utmp --disable-utmpx --disable-wtmp \
    --disable-wtmpx --disable-pututline --disable-pututxline --disable-harden CC=mips-linux-gcc \
    CFLAGS="-Os -ffunction-sections -fdata-sections" LDFLAGS="-Wl,--gc-sections"
  make -j12 PROGRAMS="dropbear dropbearkey scp" MULTI=1; mips-linux-strip dropbearmulti' > "$T/dropbear.log" 2>&1
cp overlay-src/fwupdate.c overlay-src/wlan-scan.c "$T/"; DIR842_WORKDIR=/oemac tools/krun.sh "$T" sh -euc '
  for p in fwupdate wlan-scan; do mips-linux-gcc -std=gnu99 -Os -Wall -Werror -o $p $p.c; mips-linux-strip $p; done'
ls -l "$T/fwupdate" "$T/wlan-scan" "$T/busybox/busybox" "$T/dropbear/dropbearmulti"
