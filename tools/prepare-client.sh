#!/bin/bash
# Build tree with the C Wi-Fi driver (client mode) in place of D-Link's precompiled one.
# usage: tools/prepare-client.sh [TREE]   (default build/client)
set -euo pipefail
cd "$(dirname "$0")/.."
T=${1:-build/client}; tools/prepare.sh "$T"
D=$T/sdk/rtl819x/linux-2.6.30/drivers/net/wireless/rtl8192cd
V=build/dlink-wlan; rm -rf $V; mv "$D" $V
rsync -a vendor/edimax/src/target/linux/realtek/files/drivers/net/wireless/rtl8192cd "$(dirname "$D")/"
# D-Link's tuning tables and radio firmware for this board
rm -rf "$D/data_8812" "$D/WlanHAL/Data/8192E"
cp -r $V/data_8812_DIR_842_B1 "$D/data_8812"; cp -r $V/WlanHAL/Data/8192E_DIR842B1_2g "$D/WlanHAL/Data/8192E"
for p in patches/wlan/*.patch; do [ -e "$p" ] && patch -d "$D" -p1 --no-backup-if-mismatch < "$p"; done
K=$T/sdk/rtl819x/linux-2.6.30
for p in patches/board/*.patch; do patch -d "$T/sdk/rtl819x/boards/rtl819xD" -p1 --no-backup-if-mismatch < "$p"; done
for p in patches/client-kernel/*.patch; do patch -d "$K" -p1 --no-backup-if-mismatch < "$p"; done
sed -i 's/^# CONFIG_RTL_CLIENT_MODE_SUPPORT is not set/CONFIG_RTL_CLIENT_MODE_SUPPORT=y/' "$K/.config"
sed -i "s/^# CONFIG_UNIX98_PTYS is not set/CONFIG_UNIX98_PTYS=y/" "$K/.config"     # the stock kernel allows only two terminals
yes "" | tools/krun.sh "$T" make oldconfig > "$T/oldconfig.log" 2>&1 || true
grep -q '^CONFIG_RTL_CLIENT_MODE_SUPPORT=y' "$K/.config"
echo "client tree ready in $T"
