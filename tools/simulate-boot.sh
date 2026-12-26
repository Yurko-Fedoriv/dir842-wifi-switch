#!/bin/bash
# Run the boot scripts in a container with stand-ins for hardware commands and show what they would do.
# usage: tools/simulate-boot.sh IMAGE.sqfs [nomac]
cd "$(dirname "$0")/.."
docker run --rm --network none -v "$PWD:/w:ro" dir842-build bash -c '
  unsquashfs -q -n -d /r /w/'"$1"' >/dev/null; mkdir -p /stub /flash
  for c in mount ifconfig brctl iwpriv insmod iptables dnsmasq udhcpc udhcpd dev-diag route telnetd dev-shell dev-once dev-deadman sync dropbear dropbearkey wlan-keep dd; do printf "#!/bin/sh\necho \"  $c \$*\" >> /trace\n" > /stub/$c; done
  if [ "'"${2:-}"'" = nomac ]; then printf "#!/bin/sh\nexit 16\n"; else printf "#!/bin/sh\n[ \$1 = get ] && echo \$2=0011223344ff || echo HW_WLAN0_11N_XCAP=25\n"; fi > /stub/flash
  chmod +x /stub/*; cp /r/etc/router.conf /etc/; mkdir -p /lib/wlan; : > /lib/wlan/rtl8192cd.ko; echo testtest > /flash/home.key; echo testtest > /flash/mgmt.key
  for f in net-up unit-mac dhcp-event ssh-up wlan-guard wlan-up wlan-cal; do cp /r/bin/$f /usr/local/bin/; done
  sed -i "s/^sleep 60/sleep 0/" /usr/local/bin/wlan-guard
  sed "s#^export PATH=.*#export PATH=/stub:/usr/local/bin:/bin:/usr/bin#; s#> /proc/sys/net/ipv4/ip_forward#> /dev/null#" /r/etc/init.d/rcS > /rcS
  sed -i "s#> /proc/sys/net/ipv4/ip_forward#> /dev/null#; s#> /proc/hw_nat#> /dev/null#" /usr/local/bin/net-up /usr/local/bin/dhcp-event; sed -i "s#> /proc/rtk_vlan_support#> /dev/null#; s#> /dev/urandom#> /dev/null#; s#^while echo 60 > /proc/heartbeat; do sleep 15; done#true#" /rcS
  dash /rcS; sleep 1.5; cat /trace; echo "--- log"; cat /var/log/boot.log /var/log/wlan-up 2>/dev/null; echo "--- dhcp event"; : > /trace
  PATH=/stub:/usr/local/bin:/bin:/usr/bin interface=br0 ip=10.0.0.5 subnet=255.255.255.0 router=10.0.0.1 dns="1.1.1.1 9.9.9.9" timeout 3 dash /usr/local/bin/dhcp-event bound; tail -4 /trace; cat /var/tmp/resolv.conf' 2>&1
