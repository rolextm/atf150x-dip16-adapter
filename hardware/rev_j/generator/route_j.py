#!/usr/bin/env python3
"""Autoroute top board with freerouting. Usage: LAYERS=2|4 python3 route_j.py   (FR = path to freerouting AppRun)"""
import os, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
FR = os.environ.get("FR", "/tmp/frx/squashfs-root/AppRun")
pcb = os.path.join(HERE, "top", "top.kicad_pcb")
dsn, ses = "/tmp/rj_top.dsn", "/tmp/rj_top.ses"
mm = pcbnew.FromMM
LAYERS = int(os.environ.get("LAYERS", "2"))

b = pcbnew.LoadBoard(pcb)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.15)
ds.m_MinClearance = mm(0.27)
ds.m_CopperEdgeClearance = mm(0.4)
ds.m_ViasMinSize = mm(0.9)
ds.m_ViasMinAnnularWidth = mm(0.15)
ds.m_MinThroughDrill = mm(0.5)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(mm(0.32)); nc.SetTrackWidth(mm(0.2)); nc.SetViaDiameter(mm(0.9)); nc.SetViaDrill(mm(0.5))
b.SetCopperLayerCount(LAYERS)
for t in list(b.GetTracks()):
    if t.GetNetname() in os.environ.get('RIP', '').split(','):
        b.RemoveNative(t)
if not b.Zones():
    x0, y0, x1, y1 = [mm(v) for v in (0, 0, 16.2, 26.5)]
    planes = [(pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+5V")] if LAYERS == 4 else [(pcbnew.B_Cu, "GND")]
    for layer, netname in planes:
        z = pcbnew.ZONE(b)
        z.SetLayer(layer); z.SetNet(b.FindNet(netname))
        z.SetLocalClearance(mm(0.32)); z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(x, y)
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.ExportSpecctraDSN(b, dsn)
nc.SetClearance(mm(0.27)); ds.m_CopperEdgeClearance = mm(0.25)
if os.environ.get('FONLY'):
    d = open(dsn).read()
    d = d.replace('(layer B.Cu\n      (type signal)', '(layer B.Cu\n      (type power)')
    open(dsn, 'w').write(d)
b.Save(pcb)
if os.path.exists(ses): os.remove(ses)
subprocess.run([FR, "-de", dsn, "-do", ses, "-mp", "200", "-us", "greedy"], check=True)
b = pcbnew.LoadBoard(pcb)
pcbnew.ImportSpecctraSES(b, ses)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetWidth() < mm(0.15):
        t.SetWidth(mm(0.2))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(pcb)
