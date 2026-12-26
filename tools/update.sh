#!/bin/bash
# Install IMAGE on a router running a test build of this firmware, over the cable.  usage: tools/update.sh [IMAGE] [HOST]
# (On a final build use:  ssh root@HOST 'cat > /var/fw.bin && fwupdate /var/fw.bin' < IMAGE)
set -euo pipefail
cd "$(dirname "$0")/.."; IMG=${1:-build/router-dev.bin}; HOST=${2:-192.168.168.2}
C=$(python3 -I tools/fwinfo.py "$IMG" build/chk); grep -q ': BOOTS' <<<"$C" && grep -q ': SAFE' <<<"$C" && grep -q '(0 = valid)$' <<<"$C" || { echo "$C"; exit 1; }
ME=$(ip -4 route get "$HOST" | sed -n 's/.* src \([0-9.]*\).*/\1/p'); D=$(mktemp -d); trap 'kill $P 2>/dev/null; rm -r "$D"' EXIT
cp "$IMG" "$D/fw.bin"; cp build/client/fwupdate "$D/"
python3 -I -m http.server 8098 --bind "$ME" --directory "$D" >/dev/null 2>&1 & P=$!; sleep 1
S=$(md5sum < "$IMG" | cut -d' ' -f1)
tools/rsh.py -H "$HOST" -t 40 "cd /var; rm -f /flash/second-start; wget -q -O fw.bin http://$ME:8098/fw.bin && wget -q -O fwupdate http://$ME:8098/fwupdate && chmod +x fwupdate && [ \"\$(md5sum < fw.bin | cut -d' ' -f1)\" = $S ] && ./fwupdate fw.bin"
