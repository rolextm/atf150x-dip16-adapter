#!/usr/bin/env python3
"""ATF1502 PROM adapter Rev J: generates top/top.kicad_pcb (chip board) and bottom/bottom.kicad_pcb (DIP-16 board).
Fixes vs Rev I: U1 footprint numbering was clockwise (mirrored) -> now standard counter-clockwise, pin 1 top-left.
Run: python3 assign.py && python3 gen_j.py"""
import json, os, re
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
FPLIB = "/usr/share/kicad/footprints"
OLD = os.path.expanduser("~/Downloads/ATF1502_PROM_Adapter_TwoBoard_RevI_CornerSpacing/ATF1502_PROM_Adapter_TwoBoard_RevI_CornerSpacing_%s.kicad_pcb")
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
W, H = 16.6, 25.7
CHIP = (8.3, 14.0)
DIP_Y0, DIP_P = 3.6, 2.54
HOLE_L, HOLE_R = 1.05, 15.55
asg = {int(k): v for k, v in json.load(open(os.path.join(HERE, "assign.json"))).items()}
FIXED = {1: "TDI", 7: "TMS", 26: "TCK", 32: "TDO"}
GND_P, VCC_P = [4, 16, 24, 36], [9, 17, 29, 41]
DIP_NET = {n: f"P{n}" for n in range(1, 16) if n != 8}
DIP_NET[8], DIP_NET[16] = "GND", "+5V"
JT_NETS = ["TDI", "TMS", "TCK", "TDO", "+5V", "GND"]
JTAG = {  # 2.54 mm grid, 2.0 mm square pads: (net, x, y)
    "TDI": (7.1, 2.4), "TMS": (7.1, 4.94), "+5V": (9.64, 2.4), "GND": (9.64, 4.94), "TDO": (12.18, 2.4), "TCK": (12.18, 4.94)}


def hole_xy(dip):
    if dip <= 8:
        return HOLE_L, DIP_Y0 + DIP_P * (dip - 1)
    return HOLE_R, DIP_Y0 + DIP_P * (16 - dip)


def new_board(layers):
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(layers)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.27)
    ds.m_ViasMinSize = mm(0.9)
    ds.m_MinThroughDrill = mm(0.5)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.27)); nc.SetTrackWidth(mm(0.2)); nc.SetViaDiameter(mm(0.9)); nc.SetViaDrill(mm(0.5))
    nets = {}
    return b, nets


def net(b, nets, name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


def edge(b):
    for (x0, y0, x1, y1) in ((0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0)):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1))
        s.SetWidth(mm(0.15))
        b.Add(s)


def text(b, s, x, y, size, layer=pcbnew.F_SilkS, mirror=False, thick=None, w=None):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(w or size), mm(size))); t.SetTextThickness(mm(thick or size * 0.18))
    t.SetMirrored(mirror)
    b.Add(t)


def old_circles(b, side, layer):
    """copy the ElRaupo logo circles from the Rev I file"""
    txt = open(OLD % side).read()
    for m in re.finditer(r'\(gr_circle \(center ([\d.]+) ([\d.]+)\) \(end ([\d.]+) ([\d.]+)\).*?\(layer "(\w\.SilkS)"\)', txt):
        cx, cy, ex, ey, ly = m.groups()
        if ly != ("F.SilkS" if layer == pcbnew.F_SilkS else "B.SilkS"):
            continue
        c = pcbnew.PCB_SHAPE(b)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(layer)
        c.SetCenter(V(float(cx), float(cy))); c.SetEnd(V(float(ex), float(ey)))
        c.SetWidth(mm(0.14)); c.SetFilled(False)
        b.Add(c)


def pad(fp, num, x, y, shape, w, h, drill=0, smd=False, nm=None):
    p = pcbnew.PAD(fp)
    p.SetNumber(str(num))
    p.SetShape(shape)
    p.SetSize(pcbnew.VECTOR2I(mm(w), mm(h)))
    if smd:
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetLayerSet(p.SMDMask())
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetLayerSet(p.PTHMask())
        p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
    p.SetPosition(V(x, y))
    fp.Add(p)
    return p


def make_fp(b, ref, value=""):
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID("Custom", value.replace(" ", "_") or "X"))
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    b.Add(fp)
    return fp


def transfer_holes(b, nets, ref, netname):
    fp = make_fp(b, ref, "STACK_LINKS")
    for d in range(1, 17):
        x, y = hole_xy(d)
        p = pad(fp, d, x, y, pcbnew.PAD_SHAPE_RECT if d == 1 else pcbnew.PAD_SHAPE_CIRCLE, 1.15, 1.15, 0.55)
        p.SetNet(net(b, nets, netname[d]))
    return fp


def silk_common(b, title, layer=pcbnew.F_SilkS):
    text(b, title, 8.3, 0.72 if layer == pcbnew.F_SilkS else 0.72, 0.46, layer, layer == pcbnew.B_SilkS)


# ------------------------------------------------------------------ TOP (chip) board
def build_top(layers):
    b, nets = new_board(layers)
    for n in ["GND", "+5V"] + [f"P{i}" for i in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15)] + ["TDI", "TMS", "TCK", "TDO"]:
        net(b, nets, n)
    edge(b)
    chipnet = {}
    for dip, tq in asg.items():
        chipnet[tq] = f"P{dip}"
    chipnet.update(FIXED)
    chipnet.update({p: "GND" for p in GND_P}); chipnet.update({p: "+5V" for p in VCC_P})
    u1 = pcbnew.FootprintLoad(f"{FPLIB}/Package_QFP.pretty", "TQFP-44_10x10mm_P0.8mm")
    u1.SetReference("U1"); u1.SetValue("ATF1502AS-10AU44")
    u1.Reference().SetVisible(False); u1.Value().SetVisible(False)
    u1.SetPosition(V(*CHIP))
    for p in u1.Pads():
        sz = p.GetSize()
        p.SetSize(pcbnew.VECTOR2I(min(sz.x, mm(0.5)) if sz.x < sz.y else sz.x, min(sz.y, mm(0.5)) if sz.y < sz.x else sz.y))
        n = chipnet.get(int(p.GetNumber()))
        if n:
            p.SetNet(net(b, nets, n))
    b.Add(u1)
    transfer_holes(b, nets, "J1", DIP_NET)
    j2 = make_fp(b, "J2", "JTAG_2x3_2.54")
    for i, n in enumerate(["TDI", "+5V", "TDO", "TMS", "GND", "TCK"], 1):
        x, y = JTAG[n]
        p = pad(j2, i, x, y, pcbnew.PAD_SHAPE_RECT, 2.0, 2.0, smd=True)
        p.SetNet(net(b, nets, n))
    # decoupling: 2x100n, vertical 0603, bottom strip near the bottom VCC/GND pins
    caps = [("C1", "100n", 5.9, 22.4), ("C2", "100n", 10.7, 22.4)]
    for ref, val, x, y in caps:
        c = pcbnew.FootprintLoad(f"{FPLIB}/Capacitor_SMD.pretty", "C_0603_1608Metric")
        c.SetReference(ref); c.SetValue(val)
        c.SetPosition(V(x, y)); c.SetOrientationDegrees(0)
        c.Reference().SetVisible(False); c.Value().SetVisible(False)
        for p in c.Pads():
            p.SetNet(net(b, nets, "+5V" if p.GetNumber() == "1" else "GND"))
        b.Add(c)
    text(b, "ElRaupo ATF1502", 8.3, 24.0, 1.27, thick=0.127, w=0.85)
    text(b, "(c) ElRaupo 2026", 8.3, 25.1, 0.4)
    for n, (lx, ly) in {"TDI": (3.6, 2.2), "TMS": (3.6, 4.95), "TDO": (14.7, 2.2), "TCK": (14.7, 4.95), "+5V": (9.64, 0.9), "GND": (9.64, 6.7)}.items():
        text(b, n, lx, ly, 1.27, thick=0.127, w=0.85)
    text(b, "TOP UP | MATCH A1 TO A1", 8.3, 21.1, 0.3)
    text(b, "A1", 1.7, 1.7, 0.48)
    tri = pcbnew.PCB_SHAPE(b)
    tri.SetShape(pcbnew.SHAPE_T_POLY); tri.SetLayer(pcbnew.F_SilkS); tri.SetFilled(True); tri.SetWidth(mm(0.1))
    tri.SetPolyPoints([V(1.35, 2.85), V(2.05, 2.85), V(1.7, 2.35)])
    b.Add(tri)
    return b


# ------------------------------------------------------------------ BOTTOM (DIP-16) board
def build_bottom():
    b, nets = new_board(2)
    for n in ["GND", "+5V"] + [f"P{i}" for i in (1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15)]:
        net(b, nets, n)
    edge(b)
    dip = make_fp(b, "J1", "DIP16_BOTTOM")
    DX = (CHIP[0] - 3.81, CHIP[0] + 3.81)
    pos = {}
    for d in range(1, 17):
        x = DX[0] if d <= 8 else DX[1]
        y = DIP_Y0 + DIP_P * (d - 1 if d <= 8 else 16 - d)
        pos[d] = (x, y)
        p = pad(dip, d, x, y, pcbnew.PAD_SHAPE_RECT if d == 1 else pcbnew.PAD_SHAPE_CIRCLE, 1.55, 1.55, 0.75)
        p.SetNet(net(b, nets, DIP_NET[d]))
    transfer_holes(b, nets, "J2", DIP_NET)
    # straight one-layer connections DIP pad -> transfer hole
    for d in range(1, 17):
        hx, hy = hole_xy(d)
        t = pcbnew.PCB_TRACK(b)
        t.SetLayer(pcbnew.F_Cu); t.SetNet(nets[DIP_NET[d]])
        t.SetStart(V(*pos[d])); t.SetEnd(V(hx, hy))
        t.SetWidth(mm(0.5 if d in (8, 16) else 0.3))
        b.Add(t)
    text(b, "BOTTOM | DIP-16", 8.3, 0.72, 0.46)
    text(b, "ElRaupo", 8.3, 14.4, 0.55, pcbnew.B_SilkS, True)
    text(b, "kleine Loesungen fuer grosse Klassiker", 8.3, 15.15, 0.29, pcbnew.B_SilkS, True)
    text(b, "THIS SIDE TO PROM SOCKET", 8.3, 23.2, 0.38, pcbnew.B_SilkS, True)
    text(b, "(c) ElRaupo 2026", 8.3, 23.8, 0.38, pcbnew.B_SilkS, True)
    text(b, "SOCKET SIDE DOWN", 8.3, 24.9, 0.36, pcbnew.B_SilkS, True)
    text(b, "A1", 1.7, 1.7, 0.48)
    text(b, "MATCH A1 TO A1 | DO NOT ROTATE", 8.3, 2.1, 0.3)
    tri = pcbnew.PCB_SHAPE(b)
    tri.SetShape(pcbnew.SHAPE_T_POLY); tri.SetLayer(pcbnew.F_SilkS); tri.SetFilled(True); tri.SetWidth(mm(0.1))
    tri.SetPolyPoints([V(1.35, 2.85), V(2.05, 2.85), V(1.7, 2.35)])
    b.Add(tri)
    return b


if __name__ == "__main__":
    layers = int(os.environ.get("LAYERS", "2"))
    os.makedirs(os.path.join(HERE, "top"), exist_ok=True); os.makedirs(os.path.join(HERE, "bottom"), exist_ok=True)
    build_top(layers).Save(os.path.join(HERE, "top", "top.kicad_pcb"))
    build_bottom().Save(os.path.join(HERE, "bottom", "bottom.kicad_pcb"))
    print("written, top layers:", layers)
