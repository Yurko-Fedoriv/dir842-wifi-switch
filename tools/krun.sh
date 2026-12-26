#!/bin/bash
# Run a command in the kernel directory of TREE inside the build container (no network).
# usage: tools/krun.sh TREE COMMAND...   e.g. tools/krun.sh build/base make -j16 vmlinux
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(realpath "$1"); shift
R=/oemac/sdk/rtl819x
exec docker run --rm --network none -u "$(id -u):$(id -g)" -v "$T:/oemac" -v "$T/.config:/.config:ro" -w ${DIR842_WORKDIR:-$R/linux-2.6.30} \
  -e PATH=$R/toolchain/rsdk-1.5.5-5281-EB-2.6.30-0.9.30.3-110714/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
  -e ROOT_PATH=/oemac -e DIR_ROOT=$R -e DIR_LINUX=$R/linux-2.6.30 -e DIR_BOARD=$R/target -e DIR_USERS=$R/users -e BLACK_CAT_PATH=/oemac/libblack_cat \
  -e KBUILD_BUILD_USER=dir842 -e KBUILD_BUILD_HOST=build dir842-build "$@"
