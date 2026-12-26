#!/bin/bash
# Create a build tree from the pristine vendor source.  usage: tools/prepare.sh [TREE]   (default build/oemac)
set -euo pipefail
cd "$(dirname "$0")/.."
T=${1:-build/oemac}; V=vendor/gpl-revb/x/DIR842B1_GPL202b01_FOSS/src/oemac; S=rtl819x-SDK-v3.4.5.1/rtl819x
TC=rsdk-1.5.5-5281-EB-2.6.30-0.9.30.3-110714
mkdir -p "$T/sdk/rtl819x/toolchain" "$T/sdk/rtl819x/boards"
cp "$V/.config" "$V/.config.h" "$T/"
cp "$V/$S/.config" "$T/sdk/rtl819x/"
rsync -a --delete "$V/$S/linux-2.6.30" "$T/sdk/rtl819x/"
rsync -a "$V/$S/toolchain/$TC" "$T/sdk/rtl819x/toolchain/"
rsync -a "$V/$S/boards/rtl819xD" "$T/sdk/rtl819x/boards/"
rsync -a "$V/opensource/lib/libblack_cat" "$T/"
ln -sfn boards/rtl819xD "$T/sdk/rtl819x/target"
K=$T/sdk/rtl819x/linux-2.6.30
# perl >= 5.22 rejects defined(@array)
sed -i 's/if (!defined(@val))/if (!@val)/' "$K/kernel/timeconst.pl"
for p in patches/kernel/*.patch; do [ -e "$p" ] && patch -d "$K" -p1 --no-backup-if-mismatch < "$p"; done
echo "prepared $T"
