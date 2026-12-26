#!/bin/bash
# Build D-Link's own mksquashfs, the tool that made the stock root filesystem.  Output: build/mksquashfs
set -euo pipefail
cd "$(dirname "$0")/.."
V=vendor/gpl-revb/x/DIR842B1_GPL202b01_FOSS/src/oemac/rtl819x-SDK-v3.4.5.1/rtl819x/users
mkdir -p build/hosttools && rsync -a "$V/squashfs4.0" "$V/lzma465" build/hosttools/
S=build/hosttools/squashfs4.0/squashfs-tools
sed -i 's/= major(buf/= gnu_dev_major(buf/; s/= minor(buf/= gnu_dev_minor(buf/; s/#include <sys\/types.h>/#include <sys\/types.h>\n#include <sys\/sysmacros.h>/' $S/mksquashfs.c
docker run --rm --network none -u "$(id -u):$(id -g)" -v "$PWD:/w" -w "/w/$S" dir842-build \
  make mksquashfs CC="gcc -fcommon -w -std=gnu89 -D_7ZIP_ST" > build/hosttools/log 2>&1 || { grep -E 'error|Error' build/hosttools/log; exit 1; }
cp $S/mksquashfs build/mksquashfs; echo built build/mksquashfs
