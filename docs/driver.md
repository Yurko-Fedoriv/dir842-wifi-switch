# The Wi-Fi driver

The stock kernel contains Realtek's `rtl8192cd` driver, version 1.6, as compiler output without client mode: the handler for an association response is an empty stub
(`tools/clientmode.py` shows this in a firmware image). This firmware uses the C source of the same version from [utessel/edimax](https://github.com/utessel/edimax), with client mode switched on,
D-Link's radio tables and radio firmware for this board, and the patches in [`patches/wlan/`](../patches/wlan). It is loaded as a module.

## Joining a network

| Patch | Original driver | Changed to |
|---|---|---|
| 0002 | built into the kernel | a module, compiled without MIPS16: the module loader loses the mode bit of MIPS16 function addresses. The build checks the result |
| 0004 | the reset of the radio also drives a GPIO pin and a pin multiplexer, which on this board control the switch chip | resets the radio with the registers and values of D-Link's own driver |
| 0006 | drops packets the driver makes itself, because it compares two pointers that are both NULL | the replies of the WPA2 login get through |
| 0007 | expects the group key as the first element of the key message | searches the elements; needed when the access point uses 802.11r |
| 0008 | listens 50 ms per channel | listens for longer than a beacon interval (100 ms). In 10 of 10 scans the strongest access point is found, instead of 4 of 10 |
| 0003 | installs a key again when a login message is repeated | gives each key to the radio once per association (KRACK) |
| 0001 | client mode with 40 MHz at most | takes the 80 MHz channel of the access point |

`tests/login-test.sh` runs the login code, compiled for the router, against a simulated access point: login, key changes, repeated and forged messages.

## Send rate

The radio's own processor, an 8051, chooses the rate within a mask that the driver sets.

- **Channel width (0011).** The send descriptor takes its width from the kind of rate in one variable: only 802.11ac rates get 80 MHz. A client now starts with an 802.11ac rate there, so it sends at 80 MHz.
- **Reports (0010).** The firmware delivers its reports as packets in the receive queue, marked by bit 28 of the third descriptor word, not through the mailbox register that the driver polls. The driver
  now reads them: `fw_report` in `/proc/wlan0/sta_info` shows the current rate, and packets sent and lost. `tools/dis8051.py` disassembles the firmware.
- **Lowest rate (0013).** The firmware starts at the lowest rate of the mask and climbs one step in ten seconds or more, while about 98% of the packets arrive at the first try. The driver now removes the rates that are
  too low for the current signal, and returns them when more than 3% of the packets are lost. Full speed is available right after a join.
- **Highest rate.** `vht_txmap` in `wlan-up` leaves out MCS9 with two streams: even at a strong signal it gives 138-159 Mbit/s, against 327-336 with MCS8.
- **Scan (0016).** The width of a connection is taken from the operating channel, not from the 20 MHz the radio uses during a scan. A scan while joined no longer reduces the send rate.
- **Power-save flag (0012).** It is written into the 802.11 header of the packet, not into the kernel's packet descriptor (`sk_buff`).

Together these raise uploads from 76-206 to 247-258 Mbit/s on the WAN port, at a medium signal.

## Many devices behind one radio

An 802.11 client has one hardware address. The driver translates ("nat25"): all wired devices appear with the radio's address, and a table maps each IP address to the device that uses it.
Shortcuts remember the latest entries, so that most packets need no table lookup.

- **Several addresses per device (0018).** Entries and shortcuts are matched by hardware address *and* IP address, so any number of IP addresses can share one network card.
- **Quiet devices (0018).** Entries last a day instead of five minutes. An ARP question for an address that is not in the table is passed on to all wired devices.
- **Downloads past the bridge (0017).** The Ethernet driver keeps a list of four wired devices whose downloads can skip the kernel's bridge. The Wi-Fi driver uses all four entries instead of two.
- **The router's own packets (0009).** Packets from and to the router itself, which includes all NAT traffic of the WAN port, skip the table lookup and the bridge. Once a second one takes the normal way, to keep the tables fresh.
