# Where the parts come from

`tools/fetch-vendor.sh` downloads these into `vendor/` and checks them:

| Part | From | SHA-256 or commit |
|---|---|---|
| kernel, compilers, BusyBox, image tools: D-Link's GPL package for the DIR-842 B1, 619,225,974 bytes | [ftp.dlink.de](https://ftp.dlink.de/dir/dir-842/driver_software/DIR-842_sw_revb_GPLcode.tar.gz) | `0d813a6e81ee71ae27e9b1a4ac2db30f6ab7e6e48bdd07efa8b1ef665fbffd47` |
| stock firmware 2.02.B01, for a few programs without source (`flash`, `iwpriv`) and some with (`brctl`, `iptables`, `dnsmasq`), 5,630,818 bytes | [D-Link US](https://legacyfiles.us.dlink.com/DIR-842/REVB/FIRMWARE/DIR-842_REVB_FIRMWARE_2.02.B01.ZIP), or the [Internet Archive](https://web.archive.org/web/20230819225155/http://legacyfiles.us.dlink.com/DIR-842/REVB/FIRMWARE/DIR-842_REVB_FIRMWARE_2.02.B01.ZIP) | `94a96f043a3850c82c62ec0b2dd37e9373c72435fb1f4dafca92d664143744f9` |
| Wi-Fi driver in C | [utessel/edimax](https://github.com/utessel/edimax) | `52fc10d199aae1a3c4aff4edbbe1369bb004fe0a` |
| Dropbear 2022.83 | [mkj/dropbear](https://github.com/mkj/dropbear) | `a4689e25ec85904b9111f4e96d3994ff17b1c3e6` |

## Why they are not in this repository

GPL code may be passed on, but not everything here is clearly GPL:

- **The driver** has 425 files. 113 carry a GPL notice, 47 say "all rights reserved" without one, 16 are firmware for radio chips in binary form, most others say nothing. The build needs files of each kind.
  The files with real changes in `patches/wlan/` carry the GPL notice, except `8812_hw.c` and the makefile, which carry none.
- **D-Link's package** as a whole is offered under the GPL, but contains source files marked as proprietary or confidential by Realtek and by a maker of telephone chips.
- **The stock firmware** contains programs of D-Link and Realtek without any licence to pass them on.

This describes the notices in the files; it is not legal advice.

## If a download is gone

A copy of the D-Link files from anywhere is as good as the original if the checksum agrees: put it at `vendor/gpl-revb/src.tar.gz` or `vendor/fw-2.02.B01/fw.zip`, and the script uses it.
For the driver, any clone that has the commit will do: `DRIVER_GIT=https://example.org/some/clone tools/fetch-vendor.sh`.
