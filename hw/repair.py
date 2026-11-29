# -*- coding: utf-8 -*-
"""增量补布：把现有布线（route/thermo_clock.ses）导回新板 → 导出带已有走线的 DSN → 再跑 route.py 只补没连上的。
用 KiCad python 运行；之后 python route.py → gen_pcb.py finish。"""
import shutil
import pcbnew
import gen_pcb as G

b, nets = G.build()
G.fanout(b, nets)
print("import ses", pcbnew.ImportSpecctraSES(b, G.SES), "tracks", len(b.GetTracks()))
shutil.copy(G.SES, G.SES.replace(".ses", "_prev.ses"))
# 拆掉拥堵区域（升压电路一带）里未锁定的走线/过孔，让 Freerouting 重新找路
import sys
if len(sys.argv) >= 5:
    x0, y0, x1, y1 = map(float, sys.argv[1:5])
    rm = 0
    for t in list(b.GetTracks()):
        if t.IsLocked(): continue
        bb = t.GetBoundingBox()
        cx = (bb.GetLeft() + bb.GetRight()) / 2e6 - G.OX; cy = (bb.GetTop() + bb.GetBottom()) / 2e6 - G.OY
        if x0 < cx < x1 and y0 < cy < y1:
            b.Remove(t); rm += 1
    print("ripped", rm)
pcbnew.SaveBoard(G.PCB, b)
G.fix_models(G.PCB)
print("dsn", pcbnew.ExportSpecctraDSN(b, G.DSN))
