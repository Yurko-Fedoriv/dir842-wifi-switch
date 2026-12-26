#!/bin/bash
# Simulate N devices plugged into the router through this computer's test cable.  usage: tests/wired-devices.sh IFACE [N] [DOWNLOAD_SECS] [HOLD_SECS]
set -euo pipefail
cd "$(dirname "$0")/.."; IF=$1; N=${2:-2}; NET=dir842-wired
docker network create -d macvlan --ipam-driver null --ipv4=false -o parent="$IF" $NET >/dev/null; trap 'docker network rm $NET >/dev/null' EXIT
for i in $(seq 1 "$N"); do docker run --rm --network $NET --mac-address "02:42:de:ad:be:0$i" --cap-add NET_ADMIN --cap-add NET_RAW -e TZ="${TZ:-UTC}" \
  -v "$PWD/tests/wired-device.py:/t.py:ro" dir842-build python3 -I /t.py "wired-$i" "${3:-8}" "${4:-0}" & done; wait
