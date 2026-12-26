# Cycles per packet and stage
`stages.patch` (for the kernel directory of a copy of `build/client`) adds `/proc/pf`: working / waiting for data / waiting for code, per stage, for test images only.
Write anything to it to start, read it to stop; lines are `key calls work data code`. Keys: 1 wlan send prepare, 2 send descriptor, 3 receive shortcut, 4 refill, 5 hand over,
6 NAT fast path, 7 bridge, 8 cache maintenance, 9 send to a card, a `netif_receive_skb`, b nat25, c receive loop, e `validate_mpdu`, f `process_datafrme`, 10 reorder check,
64+n interrupt n; anything larger is the address of a tasklet (System.map). In 8192cd_cfg.h all of `__MIPS16` is switched off.
