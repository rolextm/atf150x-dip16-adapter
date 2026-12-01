#!/usr/bin/env python3
"""Choose ATF1502AS TQFP-44 I/O pins for the 14 PROM signals: short, non-crossing hole->pad lines. Writes assign.json"""
import json, random, math
import pcbnew

FP = "/usr/share/kicad/footprints/Package_QFP.pretty"
CHIP = (8.1, 12.5)
f = pcbnew.FootprintLoad(FP, "TQFP-44_10x10mm_P0.8mm")
pad = {int(p.GetNumber()): (pcbnew.ToMM(p.GetPosition().x) + CHIP[0], pcbnew.ToMM(p.GetPosition().y) + CHIP[1]) for p in f.Pads()}
assert pad[1][1] < CHIP[1] and pad[1][0] < CHIP[0], "pin 1 must be top-left"

DIP_Y0, DIP_P = 3.6, 2.54
HOLE_L, HOLE_R = 0.7, 15.5
holes = {}
for k in range(8):
    holes[k + 1] = (HOLE_L, DIP_Y0 + DIP_P * k)          # DIP pin 1..8 left column
    holes[16 - k] = (HOLE_R, DIP_Y0 + DIP_P * k)         # DIP pin 16..9 right column
SIG = [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15]
FIXED = {1: "TDI", 7: "TMS", 26: "TCK", 32: "TDO"}
GND = [4, 16, 24, 36]
VCC = [9, 17, 29, 41]
DEDICATED = [37, 38, 39, 40]                              # input-only: GCLK1, OE1, GCLR, OE2/GCLK2
FREE = [p for p in range(1, 45) if p not in FIXED and p not in GND + VCC + DEDICATED]


def seg_x(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def cost(asg):
    c = 0
    segs = [(holes[s], pad[asg[s]]) for s in SIG]
    for (h, p) in segs:
        c += math.dist(h, p)
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if seg_x(*segs[i], *segs[j]):
                c += 6.0
    # keep pins on the same side apart so every escape has room (penalise adjacent pads)
    used = sorted(asg.values())
    c += 0.8 * sum(1 for a, b in zip(used, used[1:]) if b - a == 1)
    return c


random.seed(7)
best = None
for restart in range(40):
    asg = dict(zip(SIG, random.sample(FREE, len(SIG))))
    cur = cost(asg)
    T = 6.0
    for it in range(20000):
        T = max(0.02, T * 0.9996)
        n = dict(asg)
        s = random.choice(SIG)
        if random.random() < 0.5:
            t = random.choice(SIG); n[s], n[t] = n[t], n[s]
        else:
            free = [p for p in FREE if p not in n.values()]
            n[s] = random.choice(free)
        c = cost(n)
        if c < cur or random.random() < math.exp((cur - c) / T):
            asg, cur = n, c
    if best is None or cur < best[0]:
        best = (cur, asg)
cur, asg = best
print("cost", round(cur, 2))
for s in SIG:
    print(f"DIP {s:2d} -> TQFP {asg[s]:2d}  hole {holes[s]}  pad {tuple(round(v,2) for v in pad[asg[s]])}")
json.dump({str(k): v for k, v in asg.items()}, open("assign.json", "w"), indent=1)
