#!/bin/bash
# All tests that need no router, side by side: about 90 seconds after a full build.  usage: tests/offline.sh
cd "$(dirname "$0")/.."; L=$(mktemp -d); trap 'rm -rf "$L"' EXIT; f=0
run() { "${@:2}" > "$L/$1" 2>&1 && echo "ok    $1" || { echo "FAIL  $1"; tail -n 15 "$L/$1"; return 1; }; }
P=
run "choice of access point and radio" tests/wlan-keep-test.sh & P="$P $!"
run "home address while the main router is away" tests/dhcp-outage-test.sh & P="$P $!"
run "login to the access point" tests/login-test.sh & P="$P $!"
run "interrupted and damaged updates" tests/fwupdate-test.sh build/router.bin & P="$P $!"
run "first login with a key" tests/first-login-test.sh & P="$P $!"
run "start of the system" tools/simulate-boot.sh build/router.bin.sqfs & P="$P $!"
for p in $P; do wait "$p" || f=1; done; exit $f
