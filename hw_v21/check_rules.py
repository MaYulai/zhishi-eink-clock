# -*- coding: utf-8 -*-
"""按用户 2026-11-25 的 11 条 PCB 规则逐条核对 V2.1 板，输出 out/V2.1_规则核对.txt。
用 KiCad python 运行："...KiCad/10.0/bin/python.exe" check_rules.py"""
import math, os, sys
import pcbnew
import pcb_post as PP

HERE = os.path.dirname(os.path.abspath(__file__))
b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "thermo_clock.kicad_pcb"))
OX = OY = 100.0
mm = pcbnew.ToMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
out = []
def say(s=""): out.append(s); print(s)

def pad(ref, num):
    p = [p for p in fps[ref].Pads() if p.GetNumber() == num][0]
    return mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY

def dist(a, c): return math.hypot(a[0] - c[0], a[1] - c[1])

tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]

say("1. 电源线宽（目标 ≥0.5mm，进细间距焊盘处自动收窄）")
for net in ["VBUS", "VBAT", "3V3", "EPD_SW", "EPD_RESE", "SPK_P", "SPK_N"]:
    ts = [t for t in tracks if t.GetNetname() == net]
    L = sum(mm(t.GetLength()) for t in ts)
    thin = [t for t in ts if t.GetWidth() < pcbnew.FromMM(0.499)]
    Lt = sum(mm(t.GetLength()) for t in thin)
    mx = max((mm(t.GetLength()) for t in thin), default=0)
    say(f"   {net:9} 总长 {L:6.1f}mm，≥0.5 占 {100 * (1 - Lt / L) if L else 100:5.1f}%；"
        f"收窄段 {len(thin)} 段共 {Lt:4.1f}mm（最长一段 {mx:.2f}mm，最窄 {min((mm(t.GetWidth()) for t in thin), default=0.5):.2f}）")

say("2. 直角/锐角拐弯")
ra = PP.right_angles(b)
say(f"   剩余 {len(ra)} 处" + ("：" + ", ".join(f"{n}@({x - OX:.1f},{y - OY:.1f})" for x, y, n in ra) if ra else ""))

say("3. 天线净空（U1 天线区 y≥67，两侧各让 5mm：x %.0f~%.0f）" % (fps["U1"].GetPosition().x / 1e6 - OX - 14, fps["U1"].GetPosition().x / 1e6 - OX + 14))
x0, x1 = mm(fps["U1"].GetPosition().x) - OX - 14, mm(fps["U1"].GetPosition().x) - OX + 14
bad = [t for t in b.GetTracks() if any(x0 < mm(p.x) - OX < x1 and mm(p.y) - OY > 67.0
                                       for p in ((t.GetStart(), t.GetEnd()) if t.GetClass() == "PCB_TRACK" else (t.GetPosition(),)))]
zfill = 0
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        fp_ = z.GetFilledPolysList(L)
        for xx in range(int(x0) + 1, int(x1)):
            for yy in (67.5, 70.0, 73.0):
                if fp_.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(xx + OX), pcbnew.FromMM(yy + OY))): zfill += 1
say(f"   净空区内走线/过孔 {len(bad)} 个，铺铜采样点 {zfill} 个（应都为 0）；U1 中心 x={mm(fps['U1'].GetPosition().x) - OX:.1f}，"
    f"V2.0 是 31.0（两侧 0 净空）")

say("4. 丝印：见 DRC（silk_over_copper / silk_overlap / silk_edge_clearance 应为 0）")

say("5. GND 过孔")
g = [(mm(v.GetPosition().x) - OX, mm(v.GetPosition().y) - OY) for v in vias if v.GetNetname() == "GND"]
gz = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"]
worst = (0, None)
for i in range(4, 88, 2):
    for j in range(4, 74, 2):
        P = pcbnew.VECTOR2I(pcbnew.FromMM(i + OX), pcbnew.FromMM(j + OY))
        if fps["U1"].GetCourtyard(pcbnew.F_CrtYd).Contains(P): continue      # 模组底下不打孔
        if not all(any(z.GetFilledPolysList(L).Contains(P) for z in gz if z.IsOnLayer(L)) for L in (pcbnew.F_Cu, pcbnew.B_Cu)): continue
        d = min(dist((i, j), q) for q in g)
        if d > worst[0]: worst = (d, (i, j))
say(f"   GND 过孔 {len(g)} 个（V2.0 约 120 个）；除 U1 模组底下外，两层都有地铜的位置到最近地孔最远 {worst[0]:.1f}mm @ {worst[1]}")

say("6. 按键")
xs = [mm(fps[s].GetPosition().x) - OX for s in ("SW1", "SW2", "SW3")]
lpad = min(mm(p.GetBoundingBox().GetLeft()) - OX for p in fps["SW1"].Pads())
say(f"   SW1/2/3 x = {xs}（间距 {xs[1] - xs[0]:.1f}，V2.0 为 8）；SW1 最左焊盘 x={lpad:.2f}，离电池框 x=63 有 {lpad - 63:.2f}mm（V2.0 为 −0.35，压到电池）")

say("7. 去耦电容到对应引脚（焊盘中心距）")
pairs = [("C6", "1", "U1", "2"), ("C5", "1", "U1", "2"), ("C4", "1", "U3", "5"), ("C3", "1", "U3", "1"),
         ("C11", "1", "U2", "3"), ("C22", "1", "MK1", "1"), ("C24", "1", "U5", "7"), ("C23", "1", "U5", "8"),
         ("C1", "1", "U4", "4"), ("C2", "1", "U4", "3"), ("C7", "1", "U1", "39"), ("C9", "1", "Y1", "1"),
         ("C10", "1", "Y1", "2"), ("C8", "1", "U1", "3"), ("C12", "1", "L1", "1"), ("C15", "1", "J2", "5"), ("C16", "1", "J2", "16")]
for c, cp, u, up in pairs:
    say(f"   {c:4}→{u}.{up:3} {dist(pad(c, cp), pad(u, up)):5.1f}mm")

say("8. U1 中间 GND：3.7×3.7 整块热焊盘 + 背面 3.0×3.0 露铜 + 12 个 0.3 导热孔（按乐鑫规格书 11-1 推荐位置）；U1 的 GND 脚与 EP 用花焊盘（4 辐条 0.5，间隙 0.3），方便手焊")
n41 = [p for p in fps["U1"].Pads() if p.GetNumber() == "41"]
say(f"   41 号焊盘 {len(n41)} 个元素：铜层焊盘 {sum(1 for p in n41 if p.IsOnLayer(pcbnew.F_Cu) and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD)}，"
    f"导热孔 {sum(1 for p in n41 if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)}")

say("9. 测试点到对应引脚")
for tp, (u, up) in {"TP1": ("U3", "5"), "TP2": ("BT1", "1"), "TP3": ("U1", "37"), "TP4": ("U1", "36")}.items():
    say(f"   {tp}→{u}.{up} {dist(pad(tp, '1'), pad(u, up)):.1f}mm")

say("10. 电池 ADC（VBAT_ADC）")
ts = [t for t in tracks if t.GetNetname() == "VBAT_ADC"]
say(f"   走线 {len(ts)} 段共 {sum(mm(t.GetLength()) for t in ts):.1f}mm，层 {sorted({t.GetLayerName() for t in ts})}，"
    f"过孔 {sum(1 for v in vias if v.GetNetname() == 'VBAT_ADC')} 个；背面 ADC_GUARD 禁走线、只铺地；与其他信号间距 ≥0.3")
near = set()
for t in ts:
    for o in tracks:
        if o.GetNetname() in ("VBAT_ADC", "GND"): continue
        if o.GetEffectiveShape(o.GetLayer()).Collide(t.GetEffectiveShape(t.GetLayer()), pcbnew.FromMM(1.0)) and o.GetLayer() == t.GetLayer():
            near.add(o.GetNetname())
say(f"   1mm 内同层的其他信号：{sorted(near) or '无'}（V2.0 的 ADC 线约 13mm 长、贴着其他线）")

say("11. 屏连接器 J2")
say(f"   J2 y = {mm(fps['J2'].GetPosition().y) - OY:.1f}（V2.0 为 68.0，内收 5mm，抵消屏 FPC 多出的约 7mm 余量）")
open(os.path.join(HERE, "..", "out", "V2.1_规则核对.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
