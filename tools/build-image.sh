#!/bin/bash
# Assemble the firmware from a built client tree.  usage: tools/build-image.sh [TREE] [OUT]
# Set DEV=1 for a build with a password-less telnet shell on the LAN ports (testing only).
set -euo pipefail
cd "$(dirname "$0")/.."; T=${1:-build/client}; OUT=${2:-build/router.bin}
docker run --rm --network none -e DEV="${DEV:-}" -v "$PWD:/w" -w /tmp dir842-build bash -euc '
  T=/w/'"$T"'; TC=$(ls -d $T/sdk/rtl819x/toolchain/*/lib); unsquashfs -q -n -d stock /w/build/fw-2.02.B01/r6cr.bin >/dev/null
  mkdir -p r/{bin,sbin,etc,lib/wlan,proc,sys,var,flash,usr/bin,usr/sbin} && cp -a stock/dev r/dev && mkdir -p r/dev/pts
  ln -s var/tmp r/tmp; ln -s flash/ssh r/.ssh
  # vendor programs still used: hardware settings, radio control, bridge, DNS, firewall. Not its DHCP client: that never calls the script
  cp stock/bin/flash stock/bin/iwpriv stock/bin/iptables stock/sbin/dnsmasq r/bin/
  cp -L stock/bin/brctl r/bin/ 2>/dev/null || true
  cp $T/busybox/busybox r/bin/busybox; cp $T/dropbear/dropbearmulti r/bin/dropbearmulti; cp $T/fwupdate $T/wlan-scan r/bin/
  for a in $(qemu-mips-static -L stock r/bin/busybox --help 2>&1 | sed "1,/Currently defined functions/d" | tr -d " \t\n" | tr , " "); do [ -e r/bin/$a ] || ln -s busybox r/bin/$a; done
  for a in dropbear dropbearkey scp; do ln -s dropbearmulti r/bin/$a; done
  ln -s /bin/init r/sbin/init; ln -s /bin/init r/init
  for f in passwd group hosts resolv.conf; do ln -s /var/tmp/$f r/etc/$f; done
  cp -r /w/overlay/. r/
  [ ! -s /w/local/router.conf ] || { printf "\n# from local/router.conf\n"; cat /w/local/router.conf; } >> r/etc/router.conf
  if [ -s /w/local/authorized_keys ]; then cp /w/local/authorized_keys r/etc/authorized_keys; chmod 644 r/etc/authorized_keys
  elif [ -z "$DEV" ]; then echo "WARNING: no local/authorized_keys. Nobody can log in to this image, unless the router already has keys in /flash/ssh"; fi
  chown -R 0:0 r
  printf "::sysinit:/etc/init.d/rcS\n::respawn:-/bin/sh\n" > r/etc/inittab
  cp $T/rtl8192cd.ko r/lib/wlan/
[ -z "$DEV" ] || cp /w/overlay-dev/bin/* r/bin/; chown -R 0:0 r/bin
  # shared libraries: whatever the programs need, from the toolchain first: D-Link stripped
  # functions its own programs do not use out of the stock C library
  need() { readelf -d "$1" 2>/dev/null | sed -n "s/.*NEEDED.*\[\(.*\)\]/\1/p"; }
  todo=$(for f in r/bin/*; do [ -L $f ] || need $f; done | sort -u); done_=" "
  while [ -n "$todo" ]; do n=; for l in $todo; do case "$done_" in *" $l "*) continue;; esac; done_="$done_$l "
      s=$TC/$l; [ -e $s ] || s=stock/lib/$l; [ -e $s ] || s=stock/usr/lib/$l; [ -e $s ] || { echo "missing library $l"; exit 1; }
      cp -L $s r/lib/$l; n="$n $(need r/lib/$l)"; done; todo=$n; done
  cp -L $TC/ld-uClibc.so.0 r/lib/ld-uClibc.so.0
  [ ! -d stock/usr/local/lib/iptables ] || true
  # Only strip toolchain libraries: D-Link removed the section headers from its own, and strip then ruins them
  PATH=$PATH:$(dirname $TC)/bin; for l in r/lib/*.so*; do [ ! -e $TC/${l##*/} ] || rsdk-linux-strip --strip-unneeded $l; done
  echo "checking programs"
  for f in r/bin/*; do [ -L $f ] || [ "$(head -c4 $f | tail -c3)" != ELF ] || {
      o=$(timeout 5 qemu-mips-static -L r $f --version </dev/null 2>&1 || true)
      ! echo "$o" | grep -E "load library|resolve symbol|can.t map|Illegal" || { echo "BROKEN: $f"; exit 1; }
  }; done
  # device files the scripts mention must exist: D-Link ships only a few
  for d in $(cat r/etc/init.d/rcS $(grep -lE "^#!/bin/sh" r/bin/*) | grep -v "^\s*#" | grep -oE "/dev/[a-z0-9]+" | sort -u); do [ -e r$d ] || { echo "missing device $d"; exit 1; }; done
  echo "programs:"; qemu-mips-static -L r r/bin/iptables --version; qemu-mips-static -L r r/bin/dnsmasq --version | head -1; qemu-mips-static -L r r/bin/dropbear -V 2>&1 | head -1
  mkdir -p r/var/tmp 2>/dev/null; qemu-mips-static -L r r/bin/dropbearkey -t ed25519 -f /tmp/k 2>&1 | grep -c "^ssh-ed25519"
  for f in r/etc/init.d/rcS $(grep -lE "^#!/bin/sh" r/bin/*); do qemu-mips-static -L r r/bin/busybox sh -n $f || { echo "syntax error in $f"; exit 1; }; done
  du -sh r; /w/build/mksquashfs r /w/'"$OUT"'.sqfs -comp lzma -b 1048576 -noappend -no-progress >/dev/null; chown '"$(id -u):$(id -g)"' /w/'"$OUT"'.sqfs'
python3 -I tools/mkimage.py "$OUT" --kernel "$T/kernel.body" --rootfs "$OUT.sqfs"
python3 -I tools/fwinfo.py "$OUT" build/chk | grep -E 'check|xor'
