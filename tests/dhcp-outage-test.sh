#!/bin/bash
# Does the router keep, or get back, its home address when the main router (DHCP server and gateway) is away while the Wi-Fi itself
# stays up?  Runs the router's own udhcpc and overlay/bin/dhcp-event, each situation in a closed-off network on this computer.
# usage: tests/dhcp-outage-test.sh      (about 70 s; needs the output of tools/build-userland.sh, busybox and iproute2)
set -euo pipefail
cd "$(dirname "$0")/.."
export W=$PWD T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
export LIBS=$(echo "$W"/build/client/sdk/rtl819x/toolchain/rsdk-1.5.5-5281-*)
docker run --rm --network none dir842-build cat /usr/bin/qemu-mips-static > "$T/qemu"; chmod +x "$T/qemu"
mkdir "$T/b"; for x in ifconfig route; do ln -s "$(command -v busybox)" "$T/b/$x"; done
cat > "$T/in" <<'X'
D=$T/$1; mkdir "$D"; cd "$D"; lease=86400; [ $1 = lease ] && lease=40
sed "s#/etc/router.conf#$W/overlay/etc/router.conf#; s#/proc/hw_nat#$D/nat#; s#/var/tmp/resolv.conf#$D/resolv#g" "$W/overlay/bin/dhcp-event" > event; chmod +x event
printf "%s\n" "interface v1" "start 192.168.1.180" "end 192.168.1.180" "option subnet 255.255.255.0" "option router 192.168.1.1" \
	"option dns 192.168.1.1" "option lease $lease" "lease_file $D/leases" "pidfile $D/server.pid" > server.conf; : > leases
# br0 as on the router; v0 stands for the Wi-Fi link, the other end is the main router
ip link set lo up; ip link add br0 type bridge; ip link add v0 type veth peer name v1; ip link set v0 master br0 up; ip link set br0 up
unshare -n sleep 300 & S=$!; sleep .5; ip link set v1 netns $S
main() { nsenter -t $S -n "$@"; }
on() { main ip addr add 192.168.1.1/24 dev v1; nsenter -t $S -n busybox udhcpd -f server.conf > server.log 2>&1 & P=$!; }
off() { kill $P; main ip addr flush dev v1; }		# the link stays up: the access point still sends
main ip link set v1 up
client() { PATH=$T/b:$PATH "$T/qemu" -L "$LIBS" "$W/build/client/busybox/busybox" udhcpc -f -i br0 -s "$D/event" -p "$D/pid" > client.log 2>&1 & C=$!; }
radio() { kill -USR1 $C; }				# what wlan-keep does when it changes radios
echo 192.168.1.180 > in.home; home() { ip -4 addr show br0 | grep -q "inet $(cat in.home)/24" && ip route | grep -q "^default via 192.168.1.1"; }
rescue() { ip -4 addr show br0 | grep -q "inet 192.168.168.2/24"; }
back() { t0=$(date +%s); while ! { home && ping -c1 -W1 192.168.1.1 > /dev/null 2>&1; }; do [ $(($(date +%s) - t0)) -lt 40 ] || return 1; sleep .5; done; t=$(($(date +%s) - t0)); }
r=ok; t=-; bad() { r="FAIL ($*)"; }; during="no home address"
case $1 in
fixed) C=$S; HOME_IP=192.168.1.2 HOME_MASK=255.255.255.0 HOME_GW=192.168.1.1; HOME_DNS="192.168.1.1 192.168.1.3"; sed -i 's/192.168.1.180/192.168.1.2/' in.home; interface=br0 ip=$HOME_IP subnet=$HOME_MASK router=$HOME_GW dns="${HOME_DNS:-$HOME_GW}" PATH=$T/b:$PATH ./event bound
	home && during="has its fixed address" || bad no fixed address; [ "$(cat resolv)" = "$(printf "nameserver %s\n" $HOME_DNS)" ] || bad wrong DNS servers ;;
late) client; sleep 45; home && bad address from nowhere ;;
away) on; client; back || bad no first address; off; during="keeps its home address"; for i in $(seq 45); do home || bad lost the address; sleep 1; done ;;
radio) on; client; back || bad no first address; off; sleep 2; radio; sleep 40; home && during="keeps its home address" ;;
twice) on; client; back || bad no first address; off; sleep 2; radio; sleep 4; radio; sleep 36; home && during="keeps its home address" ;;
lease) on; client; back || bad no first address; off; sleep 60; home && bad address kept after its lease ;;
esac
rescue || bad rescue address gone; kill -0 $C || bad client ended
on; back || bad home address not back after 40 s; rescue || bad rescue address gone
echo "$r  $2: $during, rescue address there; main router back: all well after $t s"
kill $C $P $S 2>/dev/null; [ "$r" = ok ]
X
one() { unshare -rn bash "$T/in" "$@" 2> "$T/$1.err" || { cat "$T/$1.err" "$T/$1/client.log"; return 1; }; }
P=; f=0
one late "router starts while the main router is away" & P="$P $!"
one away "main router restarts, Wi-Fi stays" & P="$P $!"
one radio "main router away, and the radio changes" & P="$P $!"
one twice "main router away, and the radio changes twice" & P="$P $!"
one lease "main router away until the lease runs out" & P="$P $!"
one fixed "fixed address (HOME_IP), router starts while the main router is away" & P="$P $!"
for p in $P; do wait $p || f=1; done; exit $f
