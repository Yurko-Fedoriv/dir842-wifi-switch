#!/usr/bin/env python3
"""Small 8051 disassembler for the radio firmware.  dis8051.py FILE.bin BASE START [COUNT|-f]   (-f: until the function returns)"""
import sys
b = open(sys.argv[1], "rb").read(); base = int(sys.argv[2], 0); pc = int(sys.argv[3], 0); lim = sys.argv[4] if len(sys.argv) > 4 else "40"
OPS = {}
def o(c, s): OPS[c] = s
for i, (c, s) in enumerate([(0x00,"NOP"),(0x02,"LJMP L"),(0x03,"RR A"),(0x04,"INC A"),(0x05,"INC d"),(0x10,"JBC b,r"),(0x12,"LCALL L"),(0x13,"RRC A"),(0x14,"DEC A"),(0x15,"DEC d"),
 (0x20,"JB b,r"),(0x22,"RET"),(0x23,"RL A"),(0x24,"ADD A,#"),(0x25,"ADD A,d"),(0x30,"JNB b,r"),(0x32,"RETI"),(0x33,"RLC A"),(0x34,"ADDC A,#"),(0x35,"ADDC A,d"),(0x40,"JC r"),
 (0x42,"ORL d,A"),(0x43,"ORL d,#"),(0x44,"ORL A,#"),(0x45,"ORL A,d"),(0x50,"JNC r"),(0x52,"ANL d,A"),(0x53,"ANL d,#"),(0x54,"ANL A,#"),(0x55,"ANL A,d"),(0x60,"JZ r"),
 (0x62,"XRL d,A"),(0x63,"XRL d,#"),(0x64,"XRL A,#"),(0x65,"XRL A,d"),(0x70,"JNZ r"),(0x72,"ORL C,b"),(0x73,"JMP @A+DPTR"),(0x74,"MOV A,#"),(0x75,"MOV d,#"),(0x80,"SJMP r"),
 (0x82,"ANL C,b"),(0x83,"MOVC A,@A+PC"),(0x84,"DIV AB"),(0x85,"MOV2 d,d"),(0x90,"MOV DPTR,L"),(0x92,"MOV b,C"),(0x93,"MOVC A,@A+DPTR"),(0x94,"SUBB A,#"),(0x95,"SUBB A,d"),
 (0xa0,"ORL C,/b"),(0xa2,"MOV C,b"),(0xa3,"INC DPTR"),(0xa4,"MUL AB"),(0xa5,"DB A5"),(0xb0,"ANL C,/b"),(0xb2,"CPL b"),(0xb3,"CPL C"),(0xb4,"CJNE A,#,r"),(0xb5,"CJNE A,d,r"),
 (0xc0,"PUSH d"),(0xc2,"CLR b"),(0xc3,"CLR C"),(0xc4,"SWAP A"),(0xc5,"XCH A,d"),(0xd0,"POP d"),(0xd2,"SETB b"),(0xd3,"SETB C"),(0xd4,"DA A"),(0xd5,"DJNZ d,r"),(0xe0,"MOVX A,@DPTR"),
 (0xe4,"CLR A"),(0xe5,"MOV A,d"),(0xf0,"MOVX @DPTR,A"),(0xf4,"CPL A"),(0xf5,"MOV d,A")]): o(c, s)
for n in range(8):
    o(0x01 | n << 5, "AJMP a"); o(0x11 | n << 5, "ACALL a")
for hi, s in ((0,"INC X"),(1,"DEC X"),(2,"ADD A,X"),(3,"ADDC A,X"),(4,"ORL A,X"),(5,"ANL A,X"),(6,"XRL A,X"),(7,"MOV X,#"),(8,"MOV d,X"),(9,"SUBB A,X"),(10,"MOV X,d"),(11,"CJNE X,#,r"),(12,"XCH A,X"),(13,"DJNZ X,r"),(14,"MOV A,X"),(15,"MOV X,A")):
    for k in range(10):
        c = hi << 4 | (6 + k); x = f"@R{k}" if k < 2 else f"R{k-2}"
        if hi == 13 and k < 2: s2 = f"XCHD A,{x}"
        else: s2 = s.replace("X,", x + ",", 1) if s.startswith(("MOV X", "CJNE X", "DJNZ X")) else s.replace("X", x) if s in ("INC X", "DEC X") else s[:-1] + x
        o(c, s2)
o(0xe2,"MOVX A,@R0"); o(0xe3,"MOVX A,@R1"); o(0xf2,"MOVX @R0,A"); o(0xf3,"MOVX @R1,A")
SFR = {0x81:"SP",0x82:"DPL",0x83:"DPH",0xd0:"PSW",0xe0:"ACC",0xf0:"B",0xa8:"IE"}
def dis(pc):
    p = pc - base; c = b[p]; s = OPS.get(c, f"DB {c:02x}"); i = 1; dest = None; parts = s.split(" ", 1)
    if len(parts) == 1: return 1, s, None
    m, a = parts; out = []
    if m == "MOV2":
        return 3, f"MOV {SFR.get(b[p+2], hex(b[p+2]))},{SFR.get(b[p+1], hex(b[p+1]))}", None
    for t in a.split(","):
        if t == "#": out.append(f"#0x{b[p+i]:02x}"); i += 1
        elif t == "d": out.append(SFR.get(b[p+i], f"0x{b[p+i]:02x}")); i += 1
        elif t in ("b", "/b"): v = b[p+i]; i += 1; out.append(("/" if t[0] == "/" else "") + (f"{SFR.get(v & 0xf8, hex(v & 0xf8))}.{v & 7}" if v >= 128 else f"0x{0x20 + v // 8:02x}.{v % 8}"))
        elif t == "r": r = b[p+i]; i += 1; dest = pc + i + (r - 256 if r > 127 else r); out.append(f"0x{dest:04x}")
        elif t == "L": dest = b[p+i] << 8 | b[p+i+1]; i += 2; out.append(("#" if m == "MOV" else "") + f"0x{dest:04x}"); dest = None if m == "MOV" else dest
        elif t == "a": dest = ((pc + 2) & 0xf800) | (c >> 5) << 8 | b[p+i]; i += 1; out.append(f"0x{dest:04x}")
        else: out.append(t)
    return i, m + " " + ",".join(out), dest
n = 0; far = pc
while base <= pc < base + len(b) and (lim == "-f" or n < int(lim, 0)):
    try: l, s, d = dis(pc)
    except IndexError: break
    print(f"{pc:04x}: {b[pc-base:pc-base+l].hex(' '):9} {s}"); n += 1
    if d and pc < d < pc + 200 and not s.startswith(("LCALL", "ACALL", "LJMP")): far = max(far, d)
    pc += l
    if lim == "-f" and (s in ("RET", "RETI") or s.startswith(("LJMP", "SJMP", "AJMP"))) and pc > far: break
