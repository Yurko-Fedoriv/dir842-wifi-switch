# Performance

One 660 MHz Lexra RLX5281 core (MIPS-like, 64 KB instruction cache) handles every packet between Wi-Fi and Ethernet. 330 Mbit/s are about 28,000 full-size packets a second, which leaves about 24,000 cycles for each.
More than half of the cycles are spent waiting for memory, so the changes reduce memory accesses.

| Access | Cycles |
|---|---|
| data cache miss | 65-130 |
| uncached read / write | 94 / 29 |
| register of the radio | 890 |

## Changes and their effect

Mbit/s, download / upload, medium signal.

| Change | Port | Without | With |
|---|---|---|---|
| `echo 9 > /proc/hw_nat` after an address is set: tells the kernel's NAT fast path the network mask, without which it refuses downloads although `/proc/fast_nat` says "Enabled" | WAN | 162 / 119 | 231-250 / 137-263 |
| direct path for the router's own packets (`wlan/0009`), WAN port without a bridge | WAN | 231-250 down | 252-290 down |
| send rate (`wlan/0010` to `0013`) | WAN | 252-290 / 76-206 | 294-313 / 247-258 |
| descriptors built in cached memory and written once (`wlan/0014`); code layout (`wlan/0015`, `board/0001`, `client-kernel/0004`) | WAN | 294-313 / 247-258 | 320-327 / 277-295 |
| receive shortcut for all wired devices (`wlan/0017`) | LAN | 330 down | 359 down |

**Code layout.** About 65 KB of code run for each packet, about the size of the instruction cache. The functions, chosen by call count, are placed side by side; the busiest kernel ones are in 10 KB of on-chip memory,
and the module is loaded at the address where, for the cache, the kernel's part ends.

## Cycles per packet

LAN download at a held 150 Mbit/s, 14,346 cycles in all, measured with `tools/profile/`:

| Stage | Cycles |
|---|---|
| receive loop (2406 of them waiting for data) | 3335 |
| freeing sent Ethernet packets | 1653 |
| receive shortcut | 1549 |
| frame check | 1401 |
| sending to Ethernet | 1205 |
| cache maintenance | 1116 |
| cleaning up after sending on Wi-Fi | 1004 |
| hand-over | 833 |
| others | below 550 each |

The WAN path takes about 20,300 cycles; NAT is its largest item (4300-5400).

## Measuring

- **Processor load:** `/proc/stat` does not count work done in interrupts and shows a busy router as idle. `tests/cpu-spare.py` runs a three-instruction loop at the lowest priority and reports what it gets.
- **Event counters:** `tools/perf/cp3.c` reads the counters of the RLX5281. Event 0x17 = cycles working, 0x18 = waiting for data, 0x19 = waiting for instructions, 0x24 = data cache misses, calibrated with loops of known length.
- **Channel:** `tests/channel-busy.sh` shows how much of the time other stations use the channel.
