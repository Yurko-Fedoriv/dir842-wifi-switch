#!/bin/bash
# Wait for the bootloader's recovery mode and upload IMAGE to it.  usage: tools/recovery-watch.sh IFACE IMAGE [SECONDS]
# The bootloader is recognised by its own MAC address (ARP), because its web server handles a single session and any
# aborted connection, such as a port scan, jams it (see unjam-recovery.py). IFACE needs an address in 192.168.0.0/24.
cd "$(dirname "$0")/.."; IF=$1; IMG=$2; END=$((SECONDS + ${3:-7200}))
C=$(python3 -I tools/fwinfo.py "$IMG" build/chk)
grep -q ': BOOTS' <<<"$C" && grep -q ': SAFE' <<<"$C" || { echo "refusing: image failed checks"; echo "$C"; exit 1; }
echo "watching for recovery mode"
while [ $SECONDS -lt $END ]; do
  python3 -I -c 'import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("192.168.0.1", 9))' 2>/dev/null
  sleep 1
  if ip neigh show 192.168.0.1 dev "$IF" | grep -q 'lladdr 56:aa:a5:'; then
    sleep 2; echo "$(date +%T) recovery mode found, uploading $IMG"
    curl -sS -m 100 --http1.0 -H 'Expect:' -F "userfile=@$IMG;type=application/octet-stream" http://192.168.0.1/ -o /dev/null -w 'http %{http_code}, sent %{size_upload} bytes\n'
    echo "$(date +%T) done, curl exit $?"; exit 0
  fi
done
echo "timed out"; exit 1
