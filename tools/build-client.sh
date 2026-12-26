#!/bin/bash
# Build kernel image and WLAN module from a prepared client tree (WLAN_TRACE=1: log join and handshake steps).  Output: TREE/kernel.body, TREE/rtl8192cd.ko
set -euo pipefail
cd "$(dirname "$0")/.."; T=${1:-build/client}
tools/krun.sh "$T" sh -euc '
  make -j12 vmlinux; make -j12 '"${WLAN_TRACE:+WLAN_TRACE=1}"' SUBDIRS=drivers/net/wireless/rtl8192cd LDFLAGS_MODULE="-T drivers/net/wireless/rtl8192cd/hot.lds" modules
  make -C rtkload || true          # its last step calls a check this cvimg lacks; the result is verified below
  test rtkload/nfjrom -nt vmlinux; cp rtkload/nfjrom /oemac/kernel.body
  ! rsdk-linux-readelf -sW drivers/net/wireless/rtl8192cd/rtl8192cd.ko | grep -i mips16 || { echo "*** MIPS16 code in the module"; exit 1; }
  rsdk-linux-strip --strip-unneeded -o /oemac/rtl8192cd.ko drivers/net/wireless/rtl8192cd/rtl8192cd.ko
  rsdk-linux-size vmlinux /oemac/rtl8192cd.ko' > "$T/build.log" 2>&1 || { grep -E ' error:|\*\*\*|undefined' "$T/build.log" | head -20; exit 1; }
grep -E 'WARNING: .* undefined' "$T/build.log" && exit 1
tail -3 "$T/build.log"; ls -l "$T/kernel.body" "$T/rtl8192cd.ko"
