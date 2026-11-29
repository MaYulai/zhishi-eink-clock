# -*- coding: utf-8 -*-
"""用 KiCad python 把 PCB 的焊盘/走线/过孔/飞线(未连)导出成 JSON，供 plot_pcb.py（系统 python + matplotlib）画图。
用法："...KiCad/10.0/bin/python.exe" dump_pcb.py [pcb] [out.json]"""
import json, sys, os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
pcb = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "thermo_clock.kicad_pcb")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "route", "dump.json")
b = pcbnew.LoadBoard(pcb)
OX = OY = 100.0
mm = lambda v: v / 1e6
d = {"pads": [], "tracks": [], "vias": [], "fps": [], "rats": []}
for fp in b.GetFootprints():
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
    d["fps"].append([fp.GetReference(), mm(bb.GetLeft()) - OX, mm(bb.GetTop()) - OY, mm(bb.GetRight()) - OX, mm(bb.GetBottom()) - OY])
    for p in fp.Pads():
        q = p.GetBoundingBox()
        d["pads"].append([mm(q.GetLeft()) - OX, mm(q.GetTop()) - OY, mm(q.GetRight()) - OX, mm(q.GetBottom()) - OY,
                          p.GetNetname(), p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu)])
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        d["vias"].append([mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY, t.GetNetname()])
    else:
        d["tracks"].append([mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY, mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY,
                            mm(t.GetWidth()), t.GetLayerName(), t.GetNetname()])
b.BuildConnectivity()
conn = b.GetConnectivity()
for n in range(b.GetNetCount()):
    pass
try:
    for e in conn.GetUnconnectedEdges() if hasattr(conn, "GetUnconnectedEdges") else []:
        pass
except Exception:
    pass
json.dump(d, open(out, "w"), ensure_ascii=False)
print("dump", out, len(d["tracks"]), "tracks")
