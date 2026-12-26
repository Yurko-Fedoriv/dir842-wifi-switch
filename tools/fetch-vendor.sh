#!/bin/bash
# Download the public sources this firmware is built from into vendor/ (about 650 MB, 3.5 GB unpacked) and check them.  usage: tools/fetch-vendor.sh
# Nothing of this is part of the repository; docs/sources.md says why, and what to do when a download is gone.
# Files already in vendor/ are used as they are if their checksum is right.
set -euo pipefail
cd "$(dirname "$0")/.."
ok() { [ -f "$1" ] && echo "$2  $1" | sha256sum -c --status; }
get() {	# get FILE SHA256 URL...: the first address that delivers the right file
	local f=$1 sum=$2 u; shift 2; mkdir -p "$(dirname "$f")"
	for u in "$@"; do
		ok "$f" "$sum" && break; echo "downloading $f from $(echo "$u" | cut -d/ -f3)"
		c=0; curl -fL --retry 3 -C - -o "$f.part" "$u" || c=$?		# goes on where an earlier attempt stopped
		case $c in 22|33) rm -f "$f.part"; c=0; curl -fL --retry 3 -o "$f.part" "$u" || c=$?;; esac
		[ $c != 0 ] || mv "$f.part" "$f"
	done
	ok "$f" "$sum" || { echo "$f: could not be downloaded, or is not the right file. See docs/sources.md" >&2; exit 1; }; echo "ok  $f"
}
O=legacyfiles.us.dlink.com/DIR-842/REVB/FIRMWARE/DIR-842_REVB_FIRMWARE_2.02.B01.ZIP
get vendor/fw-2.02.B01/fw.zip 94a96f043a3850c82c62ec0b2dd37e9373c72435fb1f4dafca92d664143744f9 \
	"https://$O" "https://web.archive.org/web/20230819225155id_/http://$O"
get vendor/gpl-revb/src.tar.gz 0d813a6e81ee71ae27e9b1a4ac2db30f6ab7e6e48bdd07efa8b1ef665fbffd47 \
	https://ftp.dlink.de/dir/dir-842/driver_software/DIR-842_sw_revb_GPLcode.tar.gz
[ -d vendor/fw-2.02.B01/x ] || python3 -I -m zipfile -e vendor/fw-2.02.B01/fw.zip vendor/fw-2.02.B01/x
[ -d vendor/gpl-revb/x/DIR842B1_GPL202b01_FOSS ] || { echo "unpacking"; mkdir -p vendor/gpl-revb/x; tar -xzf vendor/gpl-revb/src.tar.gz -C vendor/gpl-revb/x --no-same-owner; }
C=52fc10d199aae1a3c4aff4edbbe1369bb004fe0a; D=target/linux/realtek/files/drivers/net/wireless/rtl8192cd
if [ ! -f vendor/edimax/src/$D/8192cd_rx.c ]; then
	rm -rf vendor/edimax/src; git clone -q --filter=blob:none --no-checkout "${DRIVER_GIT:-https://github.com/utessel/edimax}" vendor/edimax/src
	git -C vendor/edimax/src sparse-checkout set $D; git -C vendor/edimax/src checkout -q $C
fi
[ "$(git -C vendor/edimax/src rev-parse HEAD)" = $C ]; echo "ok  vendor/edimax/src"
S=a4689e25ec85904b9111f4e96d3994ff17b1c3e6
[ -d vendor/dropbear/src ] || git -c advice.detachedHead=false clone -q --depth 1 --branch DROPBEAR_2022.83 https://github.com/mkj/dropbear vendor/dropbear/src
[ "$(git -C vendor/dropbear/src rev-parse HEAD)" = $S ]; echo "ok  vendor/dropbear/src"
python3 -I tools/fwinfo.py vendor/fw-2.02.B01/x/DIR842B1_FW202B01.bin build/fw-2.02.B01 > /dev/null; echo "ok  stock firmware unpacked to build/fw-2.02.B01"
