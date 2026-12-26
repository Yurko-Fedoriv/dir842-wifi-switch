#!/bin/bash
# Run overlay/bin/wlan-keep against a pretend radio and clock: which access point does it end up on?
set -euo pipefail
cd "$(dirname "$0")/.."
N=5	# parts, side by side: each runs every Nth scenario in a container of its own
part() { docker run --rm --network none -e N=$N -e PART=$1 -v "$PWD:/w:ro" dir842-build bash -c '
mkdir -p /b /proc2 /flash /var/log /at; cp /w/overlay/etc/router.conf /etc/; : > /ev
# Pretend radio. /near: the access points in reach, "address signal" each. "any" joins what is in /any, one entry per
# attempt (last one repeats), as a quick scan can miss the best. /refuse: this one is seen but does not let us in.
cat > /b/tryjoin <<"X"
#!/bin/sh
w=$(cat /want 2>/dev/null); case $w in 000000000000|"") w=$(head -1 /any); [ $(wc -l < /any) -gt 1 ] && sed -i 1d /any;; esac
s=$(sed -n "s/^$w //p" /near); [ -n "$s" ] && ! grep -q "$w" /refuse || { : > /info; exit; }
echo "$(cat /clock) join $w" >> /ev; printf "    ieee8021x_ctrlport: 1\n    hwaddr: $w\n    rssi: $s (1 1)\n" > /info
X
cat > /b/iwpriv <<"X"
#!/bin/sh
# a driver that is up and not joined keeps searching, and follows a change at once
echo "${3#bssid2join=}" > /want; [ -e /up ] && [ ! -s /info ] && tryjoin
X
cat > /b/ifconfig <<"X"
#!/bin/sh
if [ "$1" = wlan1 ]; then : > /info1; [ "$2" = up ] && [ -e /has24 ] && printf "    ieee8021x_ctrlport: 1\n    hwaddr: cccccccccccc\n    rssi: 50 (1 1)\n" > /info1; exit; fi
[ "$2" = down ] && { : > /info; rm -f /up; exit; }
touch /up; tryjoin
X
cat > /b/wlan-scan <<"X"
#!/bin/sh
echo "$(cat /clock) look" >> /looks; sed "s/ / 36 /; s/\$/ $2/" /near
X
cat > /b/gone <<"X"
#!/bin/sh
# gone ADDRESS: this access point is switched off; the driver notices and searches by itself
sed -i "/^$1/d" /near; grep -q "$1" /info && { : > /info; tryjoin; }
X
cat > /b/come <<"X"
#!/bin/sh
# come ADDRESS SIGNAL: this access point is switched on; a driver that is up and not joined finds it by itself
echo "$1 $2" >> /near; echo $1 > /any; [ -s /info ] || [ ! -e /up ] || tryjoin
X
cat > /b/sleep <<"X"
#!/bin/sh
c=$(($(cat /clock) + $1)); echo $c > /clock; for f in /at/*; do [ -e $f ] && [ $c -ge ${f##*/} ] && { sh $f; rm $f; }; done; [ $c -lt $(cat /end) ] || kill $(cat /pid)
X
cat > /b/brctl <<"X"
#!/bin/sh
# the bridge: a list of radios. Both at once is a network loop
grep -vx "$3" /br > /br2; [ $1 = addif ] && echo $3 >> /br2; mv /br2 /br; echo "$(cat /clock) $1 $3" >> /brlog; [ $(wc -l < /br) -le 1 ] || touch /loop
X
printf "#!/bin/sh\necho announced >> /brlog\n" > /b/arping; cp /b/arping /b/killall; chmod +x /b/*; export PATH=/b:$PATH
sed "s#/proc/wlan0/sta_info#/info#; s#/proc/wlan1/sta_info#/info1#; s#/proc/uptime#/clock#g; s#> /proc/gpio_led#> /led#" /w/overlay/bin/wlan-keep > /k
f=0
c=0
# run NAME WANTED-END SECONDS UPLINK MAX-JOINS MAX-LOOKS
run() { c=$((c+1)); [ $((c % N)) = $PART ] || { rm -f /at/*; : > /refuse; return 0; }; name=$1; want=$2; end=$3; up=${4:-wlan0}; echo wlan0 > /br; : > /info; : > /info1; : > /brlog; : > /looks; rm -f /up; echo 20 > /clock; echo $end > /end; : > /ev; echo ${HOLD:-000000000000} > /want; ifconfig wlan0 up
  sh -c "echo \$\$ > /pid; exec sh /k" >/dev/null 2>&1 || true; got=$(sed -n "s/.*hwaddr: //p" /info); n=$(grep -c . /ev || true); k=$(grep -c . /looks || true)
  r=ok; [ "$got" = "$want" ] && [ "$(cat /br)" = $up ] && [ ! -e /loop ] && [ $n -le ${5:-3} ] && [ $k -le ${6:-9} ] || r=FAIL
  [ $up = wlan0 ] && [ -s /info1 ] && r=FAIL	# the backup radio must be off again
  echo "$r  $name: ends on ${got:-nothing}, uplink $(cat /br), light $(cat /led); joins: $(sed "s/ join \(..\).*/ \1/" /ev | head -9 | tr "\n" ",") $k looks in $((end/60)) min; switched $(grep addif /brlog | tr "\n" " ")"
  [ $r = ok ] || f=1; rm -f /at/*; : > /refuse; : > /var/log/wlan-keep; }
A=aaaaaaaaaaaa; B=bbbbbbbbbbbb; W="$A 22"; M="$A 36"; S="$B 42"; : > /refuse
printf "$W\n$S\n" > /near; printf "$A\n" > /any; run "weak first, strong one in reach" $B 60
printf "$M\n$S\n" > /near; printf "$A\n" > /any; run "usable one first, strong one in reach" $B 60
printf "$M\n$S\n" > /near; printf "$B\n" > /any; run "strong first" $B 86400 wlan0 1 2
printf "$B 38\n$A 42\n" > /near; printf "$B\n" > /any; run "two about equal: stay" $B 86400 wlan0 1 2
printf "$W\n" > /near; printf "$A\n" > /any;     run "only a weak one, 24 hours" $A 86400 wlan0 1 50
printf "$M\n$S\n" > /near; printf "$B\n$A\n" > /any; echo "gone $B" > /at/600; run "strong one gone: use the other" $A 2400 wlan0 3 10
printf "$M\n$S\n" > /near; printf "$B\n$A\n" > /any; echo "gone $B" > /at/600; echo "echo $S >> /near" > /at/1500; run "strong one gone and back" $B 4000 wlan0 3 10
# an access point that needs 97 s to restart: back on it within 4 minutes of its going away
printf "$M\n$S\n" > /near; printf "$B\n$A\n" > /any; echo "gone $B" > /at/600; echo "echo $S >> /near" > /at/697; run "strong one restarts" $B 840 wlan0 3 8
printf "$M\n$S\n" > /near; printf "$B\n$A\n" > /any; echo ": > /info; tryjoin" > /at/600; run "short break: same one again" $B 1200 wlan0 2
printf "$M\n$S\n" > /near; printf "$A\n" > /any; echo $B > /refuse; run "strong one does not let us in" $A 7200 wlan0 8 16
echo HOME_BSSID=$A > /flash/router.conf
printf "$W\n$S\n" > /near; printf "$B\n" > /any; HOLD=$A run "told to use the weak one only" $A 7200 wlan0 1 0
rm /flash/router.conf
: > /near; echo none > /any;                     run "no access point at all" "" 1200
touch /has24
: > /near; echo none > /any;                     run "no 5 GHz from the start: 2.4 GHz takes over" "" 1200 wlan1
printf "$S\n" > /near; echo $B > /any; echo "gone $B" > /at/600; run "5 GHz lost, 2.4 GHz takes over" "" 1200 wlan1
printf "$S\n" > /near; echo $B > /any; echo "gone $B" > /at/600; echo "echo $S >> /near" > /at/1500; run "5 GHz lost and back later" $B 3000
printf "$S\n" > /near; echo $B > /any; echo ": > /info" > /at/600; echo "tryjoin" > /at/604; run "5 GHz back within seconds" $B 1200
# everything starts at once: this router is up first, then 2.4 GHz, the weak access point, the strong one
rm /has24
: > /near; echo none > /any; echo "touch /has24" > /at/200; echo "come $W" > /at/230; echo "come $S" > /at/260; run "started before the home Wi-Fi" $B 720 wlan0 3 9
rm -f /has24
: > /near; echo none > /any; echo "touch /has24" > /at/43200; echo "come $W" > /at/43230; echo "come $S" > /at/43260; run "home Wi-Fi missing for 12 hours" $B 43740 wlan0 3 9
touch /has24
printf "$S\n" > /near; echo $B > /any; echo "gone $B; rm /has24" > /at/600; echo "touch /has24" > /at/780; echo "come $S" > /at/800; run "all access points restart" $B 1100
exit $f' 2>&1 | grep -v '^Terminated'; }
P=; for i in $(seq 0 $((N-1))); do part $i & P="$P $!"; done; f=0; for p in $P; do wait $p || f=1; done; exit $f
