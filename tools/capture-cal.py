#!/usr/bin/env python3
"""Read this unit's radio calibration from a router running the STOCK driver and write it as set_mib commands.
The values are specific to one router, so the output belongs in backup/ (git-ignored).  usage: capture-cal.py HOST OUT"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsh import run
NAMES = """pwrlevelCCK_A pwrlevelCCK_B pwrlevelHT40_1S_A pwrlevelHT40_1S_B pwrdiffHT40_2S pwrdiffHT20 pwrdiffOFDM
pwrlevel5GHT40_1S_A pwrlevel5GHT40_1S_B pwrdiff5G pwrdiff_5G_20BW1S_OFDM1T_A pwrdiff_5G_40BW2S_20BW2S_A
pwrdiff_5G_80BW1S_160BW1S_A pwrdiff_5G_80BW2S_160BW2S_A pwrdiff_5G_20BW1S_OFDM1T_B pwrdiff_5G_40BW2S_20BW2S_B
pwrdiff_5G_80BW1S_160BW1S_B pwrdiff_5G_80BW2S_160BW2S_B pwrdiff_20BW1S_OFDM1T_A pwrdiff_40BW2S_20BW2S_A
pwrdiff_20BW1S_OFDM1T_B pwrdiff_40BW2S_20BW2S_B preamble trswitch xcap tssi1 tssi2 ther deltaIQK deltaLCK MIMO_TR_mode
phyBandSelect macPhyMode trsw_pape_C9 trsw_pape_CC target_pwr pa_type regdomain txpwr_lmt_index led_type countrycode
countrystr disable_ch1213 disable_ch14_ofdm bcn2path add_cck1M_pwr""".split()
out = []
for w in ("wlan0", "wlan1"):
    rc, t = run("for m in " + " ".join(NAMES) + f"; do echo \"@$m\"; iwpriv {w} get_mib $m 2>&1; done", sys.argv[1], timeout=40)
    print(w, "rc", rc)
    out.append(f"### {w}\n{t}")
open(sys.argv[2], "w").write("\n".join(out))
