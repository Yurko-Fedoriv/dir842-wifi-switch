# Hardware, flash and recovery

DIR-842 revision B1: RTL8197DN (Lexra RLX5281, 660 MHz), 64 MB RAM of which Linux sees about 48, 8 MB SPI flash, RTL8812AR (5 GHz, 2x2 802.11ac), RTL8192ER (2.4 GHz, 2x2 802.11n), RTL8367R gigabit switch.

## Flash

| Offset | Content |
|---|---|
| 0x000000 | bootloader, and at 0xA000 the hardware settings: MAC addresses, radio calibration. **Never write to this part** |
| 0x030000 | JFFS2 partition for settings, `/flash` here (`mtd2`). It survives updates |
| 0x100000 | kernel (`cr6c` header, LZMA), up to 0x170000 bytes |
| 0x270000 | root filesystem (`r6cr` header, squashfs 4.0 with LZMA), to the end at 0x800000 |

An image is the kernel and root filesystem sections plus a 32-byte trailer with D-Link's hardware ID and a word that makes the XOR of the whole file 0. There is no signature.
`tools/fwinfo.py` takes images apart and checks them; `tools/mkimage.py` builds them and refuses anything that would reach below 0x100000. The squashfs carries its length at offset 8, where the bootloader looks for it.

## Recovery

- **By hand:** hold reset while connecting the power for 10 to 15 seconds, until the power light blinks; give the computer 192.168.0.100 and open `http://192.168.0.1`.
- **By itself:** the bootloader starts the same page when the root filesystem has no valid signature word. `fwupdate` relies on this: it clears the word first and writes the first block of the new root filesystem last.
  `tests/fwupdate-test.sh` interrupts an update at several points on simulated flash.
- **From a running system:** `printf '\0\0\0\0' > /dev/mtd1` clears the word. It has to be the character device; `/dev/mtdblock1` keeps the last sector in memory.
- The recovery web server handles one connection at a time. `tools/unjam-recovery.py` frees it after an aborted one; `tools/recovery-watch.sh` waits for recovery mode and uploads an image.

## Test builds

`DEV=1 tools/build-image.sh build/client build/router-dev.bin` makes an image with an open telnet shell that starts at most twice. On the second start it clears its own signature word, so any crash or power cut leads to recovery.
`tools/try-build.sh` installs such an image with a known good one ready for upload behind it. No serial port is needed: the kernel log is kept in RAM across a restart (`client-kernel/0002`) and stored after a crash.

`tools/mkshell.sh` makes D-Link's own firmware with a telnet shell added. With it, `tools/backup-flash.py` copies the flash partitions, including bootloader and calibration. A backup before the first installation is recommended;
it is specific to the router and should be kept private.

## Board notes

- Every LAN port starts as an interface of its own; `echo 0 > /proc/rtk_vlan_support` joins them.
- Hardware addresses have to be set before the first `ifconfig up`: an Ethernet port that is taken down while its link comes up cannot send afterwards.
- The radios and the switch chip have to be reset before a restart (`client-kernel/0003`).
- The switch, NAT fast-path and stock Wi-Fi code in D-Link's package is compiler-generated assembly. `struct sk_buff` and `struct net_device` must keep their layout.
- D-Link's unmodified kernel tree builds to exactly the size of the stock kernel.
- The CPU has the unaligned load and store instructions that other Lexra cores lack.
