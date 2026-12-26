#!/bin/bash
# Install a test build from the shell image, with recovery armed: if the build fails, the router ends up in recovery and
# gets the shell image back.  usage: tools/try-build.sh IFACE [IMAGE] [FALLBACK]   (log of the watcher: build/watch.log)
set -euo pipefail
cd "$(dirname "$0")/.."; IF=$1; IMG=${2:-build/router-dev.bin}; BACK=${3:-build/shell.bin}
! pgrep -f "[r]ecovery-watch.sh" >/dev/null || { echo "a recovery-watch.sh is already running"; exit 1; }
for i in {1..30}; do curl -s -m 3 -o /dev/null http://192.168.0.1/Home.html && break; sleep 3; done     # the web server starts late
DIR842_URL=http://192.168.0.1 python3 tools/webflash.py "$IMG"
sleep 4; setsid nohup tools/recovery-watch.sh "$IF" "$BACK" 28800 > build/watch.log 2>&1 < /dev/null &
sleep 30
exec tools/wait-router.sh 300
