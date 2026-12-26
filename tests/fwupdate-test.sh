#!/bin/bash
# Test overlay-src/fwupdate.c against simulated NOR flash (writes can only clear bits, erase sets a sector to 0xff).
# usage: tests/fwupdate-test.sh IMAGE      Interrupts the update at several points: the bootloader must then never see a
# valid root filesystem signature, and nothing below 0x100000 may ever change.
set -euo pipefail
cd "$(dirname "$0")/.."
docker run --rm --network none -v "$PWD:/w:ro" -e IMG="/w/$1" dir842-build bash -euc '
cat > /mock.h <<"X"
#include <unistd.h>
#include <stdlib.h>
#include <stdint.h>
static int ops, limit; static void op(void) { if (!limit) limit = getenv("STOP") ? atoi(getenv("STOP")) : 1 << 30; if (++ops > limit) _exit(9); }
static ssize_t m_pwrite(int fd, const void *b, size_t n, long at) { uint8_t o[4096]; op(); if (pread(fd, o, n, at) != (ssize_t)n) return -1;
  for (size_t i = 0; i < n; i++) o[i] &= ((const uint8_t *)b)[i]; return pwrite(fd, o, n, at); }
static int m_erase(int fd, uint32_t at) { uint8_t o[4096]; op(); for (int i = 0; i < 4096; i++) o[i] = 0xff; return pwrite(fd, o, 4096, at) == 4096 ? 0 : -1; }
X
sed -e "s#^struct section {#\#include \"/mock.h\"\n&#; s#/proc/mtd#/mtd.txt#; s#ioctl(fd, MEMERASE, &e)#m_erase(fd, at)#; s#pwrite(#m_pwrite(#g; s#reboot(RB_AUTOBOOT);#_exit(0);#; s#kill(-1, SIGKILL);##; s#sleep(2)#sleep(0)#; s#mlockall(MCL_CURRENT | MCL_FUTURE)#0#; s#if (fork()) { sleep(1); _exit(0); }##; s#setsid();##" /w/overlay-src/fwupdate.c > t.c
gcc -std=gnu99 -O1 -Wall -Wno-unused-function -fsanitize=undefined -fno-sanitize-recover=all -o t t.c
printf "mtd0: 00270000 00001000 \"a\"\nmtd1: 00590000 00001000 \"b\"\n" > /mtd.txt
fresh() { head -c 2555904 /dev/urandom > /dev/mtd0; { printf hsqs; head -c 5832700 /dev/urandom; } > /dev/mtd1; head -c 1048576 /dev/mtd0 | md5sum > low; }
low() { head -c 1048576 /dev/mtd0 | md5sum | cmp -s - low || { echo "FAIL: protected area changed"; exit 1; }; }
cat > check.py <<"X"
import struct,sys
i=open(sys.argv[1],"rb").read(); k=struct.unpack(">I",i[12:16])[0]+16; r=struct.unpack(">I",i[k+12:k+16])[0]
a=open("/dev/mtd0","rb").read()[0x100000:0x100000+k]; b=open("/dev/mtd1","rb").read()
whole=a==i[:k] and b[:r]==i[k+16:k+16+r]
print("complete" if whole else "signature valid but incomplete" if b[:4]==b"hsqs" else "incomplete, recovery")
X
fresh; ./t $IMG >/dev/null; low; [ "$(python3 check.py $IMG)" = complete ] && echo "full update: ok"
./t $IMG >/dev/null; [ "$(python3 check.py $IMG)" = complete ] && echo "same image again: ok"
for s in 1 2 3 200 400 494 495 496 700 900 1040 1043 1044 1045 1046 1047 1048; do fresh; STOP=$s ./t $IMG >/dev/null || true; low; r=$(python3 check.py $IMG); echo "stopped after $s flash operations: $r"; case $r in signature*) exit 1;; esac; done
bad() { md5sum /dev/mtd0 /dev/mtd1 > m; ! ./t bad.bin 2>err || { echo "FAIL: accepted $1"; exit 1; }; md5sum -c --quiet m; echo "refused $1: $(cut -d: -f2 err)"; }
fresh; cp $IMG bad.bin; printf X | dd of=bad.bin bs=1 seek=500000 conv=notrunc 2>/dev/null; bad "changed byte"
head -c 1500000 $IMG > bad.bin; bad "truncated"; head -c 3000000 /dev/urandom > bad.bin; bad "random data"
python3 - $IMG <<"X"
import sys,struct
i=bytearray(open(sys.argv[1],"rb").read()); i[8:12]=struct.pack(">I",0); x=0
for (w,) in struct.iter_unpack(">I",bytes(i[:-4])): x^=w
i[-4:]=struct.pack(">I",x); open("bad.bin","wb").write(i)
X
bad "kernel aimed at the bootloader (valid checksums)"'
