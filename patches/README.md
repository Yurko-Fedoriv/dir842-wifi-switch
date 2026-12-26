# Patches

Changes to D-Link's kernel tree and to Realtek's `rtl8192cd` driver (see [sources](../docs/sources.md)), made in December 2026. GPL version 2, like the code they change.
`tools/prepare-client.sh` applies them in order. How they work: [docs/driver.md](../docs/driver.md), [docs/performance.md](../docs/performance.md).

| `wlan/` | |
|---|---|
| 0001 | client mode with 80 MHz channels |
| 0002 | driver as a loadable module |
| 0003 | protection against key reinstallation (KRACK) for the client side |
| 0004 | radio reset as this board needs it |
| 0005 | optional trace of a join in the kernel log |
| 0006 | let the replies of the WPA2 login through |
| 0007 | find the group key among other elements (802.11r) |
| 0008 | listen on each channel for longer than a beacon interval |
| 0009 | direct path through the kernel for the router's own and NAT traffic |
| 0010 | read the reports of the radio's firmware |
| 0011 | send at 80 MHz |
| 0012 | write the power-save flag into the packet header |
| 0013 | lowest rate according to the signal |
| 0014 | access descriptors in uncached memory once |
| 0015 | code that runs for every packet side by side (with `board/0001`, `client-kernel/0004`) |
| 0016 | a scan keeps the channel width |
| 0017 | receive shortcut for all wired devices |
| 0018 | several IP addresses behind one wired device |

| `client-kernel/` | |
|---|---|
| 0001 | module loader and exports for the driver as a module |
| 0002 | crash log in RAM that survives a restart: `/proc/lastlog` |
| 0003 | restart when programs stop running: `/proc/heartbeat` |
| 0004 | load the module where it does not displace the kernel's busy code in the cache |

`board/0001` puts the kernel's busiest functions into on-chip memory and the others side by side.
