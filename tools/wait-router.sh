#!/bin/bash
# After installing a test build: wait for it, stop its automatic return to recovery, and report.  usage: wait-router.sh [SECS]
cd "$(dirname "$0")/.."; END=$((SECONDS + ${1:-400}))
while [ $SECONDS -lt $END ]; do
  if ping -c1 -W1 192.168.168.2 >/dev/null 2>&1 && timeout 12 tools/rsh.py -t 10 'touch /var/run/alive; cat /proc/uptime'; then echo "$(date +%T) router is up"; exit 0; fi
  sleep 2
done
echo "$(date +%T) not reachable"; exit 1
