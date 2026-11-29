# -*- coding: utf-8 -*-
"""局部返修：在已有布线（route/thermo_clock.ses）基础上，拆掉隔热槽附近离铣边太近的走线和残留短线头，
加槽禁布区后导出 DSN，再让 Freerouting 只补这几根。用 KiCad python 运行，之后 python route.py → gen_pcb.py finish。"""
import pcbnew
import gen_pcb as G

b, nets = G.build()
G.fanout(b, nets)
print("import ses", pcbnew.ImportSpecctraSES(b, G.SES), "tracks", len(b.GetTracks()))
O = G.OX
rm = 0
for t in list(b.GetTracks()):
    bb = t.GetBoundingBox()
    x0, y0, x1, y1 = bb.GetLeft() / 1e6 - O, bb.GetTop() / 1e6 - O, bb.GetRight() / 1e6 - O, bb.GetBottom() / 1e6 - O
    near = x1 > 3.5 and x0 < 9.5 and y1 > 51 and y0 < 68
    if t.GetNetname() in ("3V3", "I2C_SCL", "I2C_SDA", "GND") and near and not t.IsLocked():
        b.Remove(t); rm += 1
    elif t.GetClass() != "PCB_VIA" and t.GetNetname() == "KEY2" and t.GetLength() < 0.6e6:
        b.Remove(t); rm += 1
print("removed", rm, "left", len(b.GetTracks()))
pcbnew.SaveBoard(G.PCB, b)
G.fix_models(G.PCB)
print("dsn", pcbnew.ExportSpecctraDSN(b, G.DSN))
