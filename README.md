# DIR-842 Wi-Fi switch

Firmware that turns a **D-Link DIR-842, hardware revision B1**, into a **wireless switch**: its 5 GHz radio joins an existing Wi-Fi as a client,
and devices plugged into the router are on that network as if there were a cable.

```
                        5 GHz, 802.11ac                      LAN ports: devices on the Wi-Fi's network,
   Wi-Fi       ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~  [ DIR-842 ] ====  each with its own address from the main router
   access point         (2.4 GHz as backup)      ||
                                                 ||
                                                WAN port: a separate network behind NAT
```

The stock firmware is access-point only: its Wi-Fi driver is built without client mode. This project replaces it with the same driver built from C source, with client mode,
corrected and tuned for this board, and replaces the rest of the system with a small one that is managed over SSH.

## Features

- **LAN ports bridged to Wi-Fi.** Every wired device gets its own address from the main router. Any number of addresses per device.
- **Choice of access point.** Joins the strongest, stays on it, uses another one only while that one is gone, and returns.
- **2.4 GHz backup.** Takes over after about 30 seconds without 5 GHz and hands back once 5 GHz has been stable for a minute.
- **Separate network on the WAN port**, behind NAT, with its own DHCP and DNS. It also gives access to the router while the Wi-Fi link is down.
- **WPA2** with protection against key reinstallation (KRACK).
- **SSH** with keys. All settings in one file.
- **Updates from the running system** with `fwupdate`: the image is checked first, the bootloader is never touched, and an interrupted update ends in the bootloader's recovery page.
- **Self-monitoring**: a crash log that survives a restart, and an automatic restart when programs stop running.

## Performance

Medians against an internet speed test server, 80 MHz channel, Mbit/s. Signal as shown by `status`.

| | download | upload |
|---|---|---|
| LAN port, strong signal (62-66) | 395 | 327 |
| LAN port, medium signal (46-51) | 359 | 277 |
| WAN port (NAT), medium signal | about 300 | about 255 |
| 2.4 GHz backup, 20 MHz channel | about 35 | about 21 |

Downloads, and uploads at a strong signal, are limited by the 660 MHz processor; uploads at a medium signal by the radio link. Details: [docs/performance.md](docs/performance.md).

Eight hours under regular load: no restart, constant free memory, all 8 checked downloads intact.

## Limits

- **Hardware revision B1 only** (see the label; stock firmware 2.02). Other revisions of the DIR-842 have different chips.
- **Flashing can leave a router unusable.** The bootloader and its recovery page are not modified, but there is no guarantee.
- **Linux 2.6.30, WPA2 only**, no WPA3. Meant for use behind a main router, not directly on the internet.
- **`REGDOMAIN` has to match the location**; channels and power limits follow it. Tested with 3 (ETSI, Europe).
- **A LAN port must not be connected to the same network by cable** while the router is on it by Wi-Fi: that is a loop.
- **No ready-made images and no third-party sources** in this repository, for licence reasons: [docs/sources.md](docs/sources.md).

## Build

Needs Linux, Docker, git, curl, rsync, python3 and about 5 GB. The build downloads D-Link's GPL package and firmware and the driver source, and checks them.
D-Link's server can take half an hour for the 620 MB package; a broken download is resumed. The build itself takes a few minutes.

```bash
mkdir local
cp ~/.ssh/id_ed25519.pub local/authorized_keys      # required for the first login
printf 'HOME_SSID="my wifi"\nREGDOMAIN=3\n' > local/router.conf
./build.sh                                          # result: build/router.bin
tests/offline.sh                                    # optional: all tests that need no router
```

`local/` is ignored by git. All settings: [overlay/etc/router.conf](overlay/etc/router.conf).

## Install

1. Unplug the router. Connect a computer to a LAN port and give it the address `192.168.0.100/24`.
2. Hold the reset button while plugging the power back in, for 10 to 15 seconds, until the power light blinks.
3. Open `http://192.168.0.1` and upload `build/router.bin`. Do not cut the power.
4. Give the computer the address `192.168.168.100/24`, wait until `192.168.168.2` answers to ping, and log in: `ssh root@192.168.168.2`
5. Run `wifi-join`, enter the Wi-Fi password, then `reboot`. The Internet light blinks while the router searches and stays on when it has joined.

Steps 4 and 5 are verified in emulation (`tests/first-login-test.sh`), not on a factory-fresh router.

**Back to the stock firmware:** upload D-Link's `DIR842B1_FW202B01.bin` in the same recovery page.

## Use

| From | Address |
|---|---|
| a LAN port | `192.168.168.2`, always (computer needs an address in 192.168.168.x) |
| WAN port | `192.168.50.1` |
| the Wi-Fi's network | the one from the main router, or `HOME_IP` |

```
status              connection, signal, addresses, last events
wlan-scan wlan0     access points in reach: address, channel, signal, name
wifi-join           set the Wi-Fi password
set-password        allow SSH with a password too
```

Settings changed on the router go into `/flash/router.conf`, which survives restarts and updates. Update:

```bash
ssh root@ADDRESS 'cat > /var/fw.bin && fwupdate /var/fw.bin' < build/router.bin
```

## Contents

| | |
|---|---|
| [`patches/`](patches) | changes to the Wi-Fi driver (`wlan/`) and the kernel (`client-kernel/`, `board/`) |
| [`overlay/`](overlay) | the system on the router: boot script, settings, choice of access point |
| [`overlay-src/`](overlay-src) | C programs: updater and scanner |
| [`overlay-dev/`](overlay-dev) | additions for test builds |
| [`tools/`](tools) | build, image format, recovery upload, flash backup, profiling, 8051 disassembler |
| [`tests/`](tests) | simulated router, access point and network; measuring tools |
| [`docs/`](docs) | [driver](docs/driver.md), [performance](docs/performance.md), [hardware, flash and recovery](docs/hardware.md), [sources](docs/sources.md) |

## Licence

GPL version 2, like the kernel and the driver the patches apply to; see [LICENSE](LICENSE).
Based on D-Link's GPL release for the DIR-842 B1, Realtek's rtl8192cd driver as published in [utessel/edimax](https://github.com/utessel/edimax), BusyBox and Dropbear.
Not affiliated with or endorsed by D-Link or Realtek.
