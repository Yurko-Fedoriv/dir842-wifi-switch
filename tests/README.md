# Tests and measuring tools

## Without a router

`tests/offline.sh` runs these side by side after a full build, in under two minutes:

| | |
|---|---|
| `wlan-keep-test.sh` | choice of access point and radio, against a pretend radio and clock: access points that vanish, return, refuse or are missed by a scan |
| `dhcp-outage-test.sh` | the router's own DHCP client while the main router is away, restarts, or comes back late |
| `login-test.sh` | the driver's WPA2 login code, compiled for the router and emulated, against a pretend access point |
| `first-login-test.sh` | SSH login to a router with empty settings and a key built into the image |
| `fwupdate-test.sh IMAGE` | the updater on simulated flash: interrupted, and with damaged images |
| `tools/simulate-boot.sh` | the boot script, with every command that touches hardware recorded instead of run |

## With a router

| | |
|---|---|
| `wired-devices.sh IFACE` | pretends that several devices are plugged in, each with its own address (Docker, macvlan) |
| `speed-device.py` | the same for one device, measuring speed. Runs in a container like the one in `wired-devices.sh` |
| `cpu-spare.py down\|up MBIT...` | how much of the processor is left over at a held speed |
| `channel-busy.sh` | how busy the 5 GHz channel is with other people's traffic |
| `antennas.py` | live signal of each antenna, to find out which is which |
| `long-run.py HOURS LOGFILE` | hours of regular load; writes down everything that goes wrong |

They take their settings from the environment:

| | |
|---|---|
| `ROUTER` | address of the router, default `192.168.168.2` |
| `ROUTER_SSH` | command that is given HOST and COMMAND, instead of `ssh root@HOST COMMAND` |
| `SPEED_HOST` | `host:port` of a speed test server that offers `/download?size=N` and `/upload`. Use one that you may put load on |
| `GATEWAY` | main router, for `long-run.py`, if the computer's own gateway is not the right one |
