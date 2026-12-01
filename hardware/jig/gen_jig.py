#!/usr/bin/env python3
"""3D-printable pogo-pin programming jig for the 2x3 JTAG pads (J2) of board_B.
Writes base.stl and bridge.stl (bridge already rotated into print orientation: top face on the bed).
Needs: pip install trimesh manifold3d numpy.   All dimensions in mm - adjust PARAMETERS to your pogo pins."""
import numpy as np, trimesh as tm, os
from trimesh.transformations import translation_matrix as T

# ---------------- PARAMETERS ----------------
BARREL_D = 0.99    # pogo barrel (thick part) diameter  -> MEASURE
PLUNGER_D = 0.7    # plunger/tip diameter that must pass the stop -> MEASURE (must be < BARREL_D)
EXTRA = 0.45       # clearance added to the channel diameters
TIP_HOLE_D = 0.9   # hole below the stop: must be < BARREL_D (0.99) so the barrel stops, > plunger tip
E = 3.5            # plunger length sticking out below the stop (tip = pad when pushed in a bit)
BARREL_LEN = 7.0   # length of the channel for the barrel (above the stop); longer pins just stick out
TILT_X = 30.0      # degrees from vertical, left pads lean left, right pads lean right
TILT_Y = 15.0      # degrees from vertical, north pad row leans north, south row leans south, middle row straight
BOARD_W, BOARD_L, BOARD_T = 16.2, 26.5, 1.6
POCKET_CL = 0.15   # clearance board <-> pocket per side
LEG_W = 6.0        # width of bridge legs
WALL = 1.8         # minimum material around channels
BASE_T = 5.0       # base thickness (board top = z 0, base top = z 0)
LEG_DEPTH = 2.0    # depth of leg pockets
SCREW_D = 3.4      # M3 clearance hole; nut trap in the base underside
# Board coordinates: x to the right, y = 0 at the top board edge, pointing "up" the sheet (board spans y -26.5..0), z up from pad surface
PADS = [(7.47, -3.00), (8.74, -3.00), (7.47, -4.27), (8.74, -4.27), (7.47, -5.54), (8.74, -5.54)]  # J2_1..J2_6
NAMES = ["J2_1 +5V", "J2_2 GND", "J2_3 TCK", "J2_4 TDO", "J2_5 TMS", "J2_6 TDI"]
CX = BOARD_W / 2

def unit(v): v = np.array(v, float); return v / np.linalg.norm(v)

def cyl(a, b, d):
    a, b = np.array(a, float), np.array(b, float)
    h = np.linalg.norm(b - a)
    c = tm.creation.cylinder(radius=d / 2, height=h, sections=48)
    M = tm.geometry.align_vectors([0, 0, 1], (b - a) / h)
    M[:3, 3] = (a + b) / 2
    c.apply_transform(M)
    return c

def box(x0, x1, y0, y1, z0, z1):
    b = tm.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

def union(ms): return tm.boolean.union(ms, engine="manifold")
def diff(a, bs): return tm.boolean.difference([a] + list(bs), engine="manifold")

# ---------------- pin axes ----------------
pins = []
for (px, py) in PADS:
    sx = -1 if px < CX else 1
    sy = {-3.00: 1, -4.27: 0, -5.54: -1}[round(py, 2)]
    d = unit([sx * np.tan(np.radians(TILT_X)), sy * np.tan(np.radians(TILT_Y)), 1])
    pad = np.array([px, py, 0.0])
    pins.append(dict(pad=pad, d=d, shoulder=pad + d * E))
ZC = min(p["shoulder"][2] for p in pins)             # ceiling of the arch = lowest stop
ZTOP = ZC + BARREL_LEN * min(p["d"][2] for p in pins) + 1.0
for p in pins:
    p["top"] = p["shoulder"] + p["d"] * ((ZTOP + 1 - p["shoulder"][2]) / p["d"][2])
    p["bottom"] = p["shoulder"] - p["d"] * ((p["shoulder"][2] - ZC + 3) / p["d"][2])

# ---------------- checks ----------------
def seg_dist(a0, a1, b0, b1):
    best = 1e9
    for t in np.linspace(0, 1, 60):
        pa = a0 + (a1 - a0) * t
        d = b1 - b0; s = np.clip(np.dot(pa - b0, d) / np.dot(d, d), 0, 1)
        best = min(best, np.linalg.norm(pa - (b0 + d * s)))
    return best
D1 = BARREL_D + EXTRA
mind = min(seg_dist(a["shoulder"], a["top"], b["shoulder"], b["top"]) for i, a in enumerate(pins) for b in pins[i + 1:])
print(f"min axis distance between channels: {mind:.2f} mm -> wall {mind - D1:.2f} mm (want >= 0.8)")
print(f"arch ceiling z = {ZC:.2f} mm, bridge top z = {ZTOP:.2f} mm")
for n, p in zip(NAMES, pins):
    print(n, "tip", p["pad"].round(2), "stop", p["shoulder"].round(2), "dir", p["d"].round(3))

# ---------------- one-piece holder ----------------
# Sits on the clip plate (legs reach down to the board's underside), board lies in the arch below the channels.
# Rear tab (north, away from the pads) has two M2 holes (2.2 mm, 8 mm apart) to screw it onto the clip.
ys = [p[k][1] for p in pins for k in ("pad", "shoulder", "top")]
BY0, BY1 = min(ys) - D1 / 2 - WALL, max(ys) + D1 / 2 + WALL
cav0, cav1 = -POCKET_CL - 0.15, BOARD_W + POCKET_CL + 0.15   # arch opening
BX0, BX1 = cav0 - LEG_W, cav1 + LEG_W
Z0 = -BOARD_T                                              # underside = board underside = clip plate top
TAB_LEN, TAB_T, HOLE_D, HOLE_SP = 8.0, 4.0, 2.2, 8.0
body = box(BX0, BX1, BY0, BY1, Z0, ZTOP)
tab = box(BX0, BX1, BY1 - 0.5, BY1 + TAB_LEN, ZTOP - TAB_T, ZTOP)
cuts = [box(cav0, cav1, BY0 - 1, BY1 + 1, Z0 - 1, ZC)]
for p in pins:
    cuts.append(cyl(p["shoulder"], p["top"], D1))
    cuts.append(cyl(p["bottom"], p["shoulder"] + p["d"] * 0.01, TIP_HOLE_D))
tabcuts = []
for dx in (-HOLE_SP / 2, HOLE_SP / 2):
    c = tm.creation.cylinder(radius=HOLE_D / 2, height=TAB_T + 2, sections=32)
    c.apply_translation([CX + dx, BY1 + TAB_LEN - 3.0, ZTOP - TAB_T / 2]); tabcuts.append(c)
holder = union([diff(body, cuts), diff(tab, tabcuts)])
here = os.path.dirname(os.path.abspath(__file__))
holder.export(os.path.join(here, "holder_assembled_orientation.stl"))
hp = holder.copy(); hp.apply_transform(tm.transformations.rotation_matrix(np.pi, [1, 0, 0])); hp.apply_translation([0, 0, -hp.bounds[0][2]])
hp.export(os.path.join(here, "holder.stl"))   # print orientation: top (tab) on the bed, no supports
print("total height", round(ZTOP - Z0, 2), "mm; pin stick-out above top face ~", round(15 - E - (ZTOP - ZC) / min(p["d"][2] for p in pins), 1), "mm for a 15 mm pin")
print("holder watertight", holder.is_watertight, "size", (holder.bounds[1] - holder.bounds[0]).round(1), "vol cm3", round(holder.volume / 1000, 2))

# ---------------- verify: sample channel axis (pad -> top) must be free air, tip line must hit the pad ----------------
for n, p in zip(NAMES, pins):
    ax = cyl(p["pad"], p["top"], 0.6)
    ov = tm.boolean.intersection([holder, ax], engine="manifold")
    print(n, "material on pin axis (mm3, 0 = free):", round(float(ov.volume), 4) if len(ov.faces) else 0.0,
          "| axis hits z=0 at", (p["pad"] + p["d"] * 0).round(3)[:2], "= pad")
