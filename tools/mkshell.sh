#!/bin/bash
# Stage 0: stock kernel and stock files plus an unauthenticated telnet shell on the LAN.  Output: build/shell.bin
set -euo pipefail
cd "$(dirname "$0")/.."
F=build/fw-2.02.B01
docker run --rm --network none -v "$PWD:/w" -w /tmp dir842-build bash -euc '
  unsquashfs -q -n -d r /w/'$F'/r6cr.bin >/dev/null
  cp -a r stock
  printf "\n# added: maintenance shell\ntelnetd -l /bin/sh &\n" >> r/etc/init.d/rcS
  /w/build/mksquashfs r /w/build/shell.sqfs -comp lzma -b 1048576 -noappend -no-progress >/dev/null
  unsquashfs -q -n -d back /w/build/shell.sqfs >/dev/null
  diff -r --no-dereference stock back 2>&1 | grep -v "character special\|block special" || true
  ls -lR stock/dev | awk "{print \$1,\$3,\$4,\$5,\$6,\$NF}" > a; ls -lR back/dev | awk "{print \$1,\$3,\$4,\$5,\$6,\$NF}" > b; sed -i 1d a b; diff a b && echo "device nodes identical"
  chown '"$(id -u):$(id -g)"' /w/build/shell.sqfs'
python3 -I tools/mkimage.py build/shell.bin --kernel $F/cr6c.bin --kernel-has-sum --rootfs build/shell.sqfs
