# -*- coding: utf-8 -*-
"""由 design.py 生成 PCB（布局、板框、隔热槽、天线禁布区、丝印），导出 DSN 给 Freerouting。
必须用 KiCad 自带 python 运行：
  "C:/Users/myl/AppData/Local/Programs/KiCad/10.0/bin/python.exe" gen_pcb.py place   # 生成未布线板 + DSN
  "...python.exe" gen_pcb.py finish                                                 # 导入 SES、铺铜、保存
"""
import os, sys
import pcbnew
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "thermo_clock.kicad_pcb")
DSN = os.path.join(HERE, "route", "thermo_clock.dsn")
SES = os.path.join(HERE, "route", "thermo_clock.ses")
OX, OY = 100.0, 100.0          # 板子在 KiCad 坐标里的偏移
W, H, RC = 88.0, 74.0, 2.0      # PCB 尺寸 / 圆角
MM = pcbnew.FromMM


def P(x, y): return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def fp_lib(lib):
    return {"lcsc": os.path.join(HERE, D.LCSC_FP), "thermo": os.path.join(HERE, D.LOCAL_FP)}.get(
        lib, f"{D.KI}/footprints/{lib}.pretty")


def seg(board, layer, a, b, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s)


def arc(board, layer, c, start, ang, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(*c)); s.SetStart(P(*start)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T), True)
    s.SetLayer(layer); s.SetWidth(MM(w)); board.Add(s)


def rect(board, layer, x0, y0, x1, y1, w=0.12):
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        seg(board, layer, a, b, w)


def poly(board, layer, pts, w=0.1):
    for a, b in zip(pts, pts[1:] + pts[:1]):
        seg(board, layer, a, b, w)


def text(board, layer, s, x, y, size=1.0, rot=0, mirror=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
    t.SetTextAngleDegrees(rot); board.Add(t)


def zone(board, layers, pts, net=None, rule=False, name="", fills_ok=False):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(MM(OX + x), MM(OY + y))
    if rule:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(not fills_ok); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetZoneName(name)
    else:
        z.SetNet(net); z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(MM(0.3))
        z.SetThermalReliefSpokeWidth(MM(0.35)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
    board.Add(z)
    return z


ANT_Y0 = 67.0                     # 天线区起点（U1 焊盘到 66.94 为止）
ADC_BOX = [(8.9, 64.3), (14.9, 64.3), (14.9, 65.95), (8.9, 65.95)]
LAYERS = 2      # V2 用户定：双层（4 层试过，改 4 即可切回）

def ALLCU():
    return [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu] if LAYERS == 4 else [pcbnew.F_Cu, pcbnew.B_Cu]


def build():
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(LAYERS)
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(MM(1.0))
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(MM(0.25)); nc.SetClearance(MM(0.15)); nc.SetViaDiameter(MM(0.5)); nc.SetViaDrill(MM(0.3))   # 0.3 钻孔 / ≥0.475 焊盘，嘉立创/华秋便宜档
    ds.m_MinClearance = MM(0.15); ds.m_TrackMinWidth = MM(0.15); ds.m_ViasMinSize = MM(0.5); ds.m_ViasMinAnnularWidth = MM(0.1); ds.m_MinThroughDrill = MM(0.3)
    ds.m_CopperEdgeClearance = MM(0.3); ds.m_HoleToHoleMin = MM(0.25); ds.m_HoleClearance = MM(0.2)

    # ---- 网络 ----
    nets = {}
    for n in D.nets():
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni

    # ---- 板框（圆角矩形）+ 传感器隔热 L 形槽 ----
    E = pcbnew.Edge_Cuts
    seg(b, E, (RC, 0), (W - RC, 0)); seg(b, E, (W, RC), (W, H - RC))
    seg(b, E, (W - RC, H), (RC, H)); seg(b, E, (0, H - RC), (0, RC))
    arc(b, E, (RC, RC), (0, RC), 90); arc(b, E, (W - RC, RC), (W - RC, 0), 90)
    arc(b, E, (W - RC, H - RC), (W, H - RC), 90); arc(b, E, (RC, H - RC), (RC, H), 90)
    # 竖向隔热槽：把传感器和主板热源隔开，上下都留通道走线
    poly(b, E, [(5.8, 54.0), (6.8, 54.0), (6.8, 65.0), (5.8, 65.0)])
    # 板边 0.45 走线禁布带（Freerouting 不认 KiCad 的板边间距 0.3，靠禁布区约束）
    e = 0.45
    for pts in ([(0, 0), (W, 0), (W, e), (0, e)], [(0, H - e), (W, H - e), (W, H), (0, H)],
                [(0, 0), (e, 0), (e, H), (0, H)], [(W - e, 0), (W, 0), (W, H), (W - e, H)]):
        zone(b, ALLCU(), pts, rule=True, name="EDGE_BAND", fills_ok=True)
    # 槽四周 0.45 禁布（走线离铣边 ≥0.3，满足嘉立创/华秋）
    zone(b, ALLCU(), [(5.35, 53.55), (7.25, 53.55), (7.25, 65.45), (5.35, 65.45)], rule=True, name="SLOT_KEEPOUT")

    # ---- 器件 ----
    for p in D.PARTS:
        lib, name = p["fp"]
        fp = pcbnew.FootprintLoad(fp_lib(lib), name)
        assert fp, (lib, name)
        for m in fp.Models():          # 立创 3D 模型路径改成绝对路径
            if m.m_Filename.startswith("lcsc.3dshapes"):
                m.m_Filename = os.path.join(HERE, "lib", m.m_Filename).replace("\\", "/")
        fp.SetReference(p["ref"]); fp.SetValue(p["value"] if p["value"].isascii() else p["ref"])
        x, y, rot = p["pos"]
        fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
        if p["lcsc"]:
            try:
                fp.SetField("LCSC", p["lcsc"])
                for f in fp.GetFields():
                    if f.GetName() == "LCSC": f.SetVisible(False)
            except Exception:
                f = pcbnew.PCB_FIELD(fp, fp.GetFieldCount(), "LCSC"); f.SetText(p["lcsc"]); f.SetVisible(False); fp.AddField(f)
        if not p["lcsc"]:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num == "" and pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:   # 立创封装的定位柱孔改成 NPTH
                pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
                pad.SetLayerSet(pcbnew.LSET.AllCuMask() if False else pad.UnplatedHoleMask())
            if num in p["pins"] and p["pins"][num]:
                pad.SetNet(nets[p["pins"][num]])
        # 小件位号字号收小
        r = fp.Reference(); r.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); r.SetTextThickness(MM(0.15))
        fp.Value().SetVisible(False)
        b.Add(fp)

    # ---- 4 层：In1 只做 GND 平面，不许走线（过孔可穿过） ----
    if LAYERS == 4:
        z = pcbnew.ZONE(b)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.In1_Cu); z.SetLayerSet(ls)
        o = z.Outline(); o.NewOutline()
        for x, y in [(0, 0), (W, 0), (W, H), (0, H)]: o.Append(MM(OX + x), MM(OY + y))
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(False)
        z.SetDoNotAllowZoneFills(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetZoneName("IN1_GND_PLANE_ONLY"); b.Add(z)

    # ---- 禁布区：天线下方及外侧（各层都不许铜） ----
    # V2.1：天线区（模组末端 y≥67）两侧各再让 5mm，所有铜层（含铺铜）禁布
    ux = D.U1X
    zone(b, ALLCU(), [(ux - 14.0, ANT_Y0), (ux + 14.0, ANT_Y0), (ux + 14.0, H), (ux - 14.0, H)], rule=True, name="ANT_KEEPOUT")
    # 电池 ADC（VBAT_ADC，R5/R6/C7 → U1.39）：背面不许走线/打孔，只留整块地，上下左右都是地
    zone(b, [pcbnew.B_Cu], ADC_BOX, rule=True, name="ADC_GUARD", fills_ok=True)
    # 喇叭（3020 腔体喇叭贴后盖，在 PCB 与后盖之间）占位：此区域不放器件
    rect(b, pcbnew.F_SilkS, 66.5, 6.8, 86.5, 36.0)   # 上沿让开按键上拉电阻焊盘; text(b, pcbnew.F_SilkS, "SPEAKER 3020", 76.5, 21.0, 1.0)

    # ---- 丝印：电池区、磁铁区、FPC 方向、版本 ----
    S = pcbnew.F_SilkS
    rect(b, S, 1.0, 1.0, 63.0, 36.0)
    text(b, S, "BATTERY 603562 (6x35x62)", 32, 16, 1.5)
    text(b, S, "double-side tape, no parts", 32, 19.5, 1.0)
    text(b, S, "ZHISHI THERMO CLOCK AUDIO  2026-11", 32, 30.5, 1.2)
    text(b, S, "ZHISHI V2.1", 44, 33, 0.9)
    import pcb_post as PP
    PP.clean_silk(b, OX, OY, W, H)
    return b, nets


def fix_models(path):
    """SWIG 里改 Models() 不生效：保存后直接把立创 3D 模型相对路径换成绝对路径。"""
    t = open(path, encoding="utf-8").read()
    t = t.replace('(model "lcsc.3dshapes/', '(model "' + os.path.join(HERE, "lib", "lcsc.3dshapes").replace("\\", "/") + "/")
    open(path, "w", encoding="utf-8").write(t)


def fanout(b, nets):
    """屏排线座 J2 低压脚 → 去耦电容的扇出预布线（锁定，Freerouting 不动）。
    电容排顺序与引脚顺序一致，越靠左的引脚水平段越低，嵌套不交叉。"""
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    def pp(ref, num):
        q = fps[ref].FindPadByNumber(num).GetPosition()
        return (q.x / 1e6 - OX, q.y / 1e6 - OY)
    def trk(pts, net, w=0.25):
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(MM(w))
            t.SetLayer(pcbnew.F_Cu); t.SetNet(nets[net]); t.SetLocked(True); b.Add(t)
    y0 = pp("J2", "24")[1]
    for pin, cref, dy, net in [("24", "C21", -1.18, "EPD_VCOM"), ("23", "C20", -1.63, "PREVGL"), ("22", "C19", -2.08, "EPD_VSL"),
                               ("21", "C13", -2.53, "PREVGH"), ("20", "C18", -2.98, "EPD_VSH1"), ("18", "C17", -3.43, "EPD_VDD"),
                               ("16", "C16", -4.05, "3V3")]:
        (px, py), (cx, cy) = pp("J2", pin), pp(cref, "1")
        if net == "3V3":      # 电源：出焊盘 0.5mm 后加宽到 0.5（邻脚 17 是 GND，焊盘区内只能 0.25）
            trk([(px, py), (px, py - 0.98)], net)
            trk([(px, py - 0.98), (px, y0 + dy), (cx, y0 + dy), (cx, cy)], net, w=0.5)
        else:
            trk([(px, py), (px, y0 + dy), (cx, y0 + dy), (cx, cy)], net)
    (px, py), (qx, qy) = pp("J2", "15"), pp("J2", "16")
    trk([(px, py), (qx, qy)], "3V3")          # 15/16 脚相邻同网，焊盘中心直接短接
    # Type-C 两个 VBUS 焊盘之间夹着 CC/D+/D-，自动布线常连不上 → 预布：各打一孔，背面 0.5 直连（锁定）
    def via(x, y, net):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(MM(0.3))
        try: v.SetWidth(MM(0.5))
        except TypeError: v.SetWidth(pcbnew.F_Cu, MM(0.5))
        v.SetNet(nets[net]); v.SetLocked(True); b.Add(v)
    (ax, ay), (bx, by) = pp("J1", "B4A9"), pp("J1", "A4B9")
    vx = ax - 1.2
    for y in (ay, by):
        trk([(ax, y), (vx, y)], "VBUS", w=0.5); via(vx, y, "VBUS")
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(vx, ay)); t.SetEnd(P(vx, by)); t.SetWidth(MM(0.5))
    t.SetLayer(pcbnew.B_Cu); t.SetNet(nets["VBUS"]); t.SetLocked(True); b.Add(t)
    for pin in ("17", "8"):          # 两个 GND 脚向下（座子塑胶体下方）打孔到背面地
        px, py = pp("J2", pin); vy = py + 1.45
        trk([(px, py), (px, vy)], "GND")
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(px, vy)); v.SetDrill(MM(0.3))
        try: v.SetWidth(MM(0.5))
        except TypeError: v.SetWidth(pcbnew.F_Cu, MM(0.5))
        v.SetNet(nets["GND"]); v.SetLocked(True); b.Add(v)


def place():
    b, nets = build()
    fanout(b, nets)
    pcbnew.SaveBoard(PCB, b)     # 不带铺铜导出 DSN，让 GND 也走线，保证连通；铺铜在 finish 里加
    fix_models(PCB)
    os.makedirs(os.path.dirname(DSN), exist_ok=True)
    ok = pcbnew.ExportSpecctraDSN(b, DSN)
    print("saved", PCB, "dsn", ok)


def stitch(b, gnd):
    """在空地打 GND 缝合孔，连通上下层铺铜；离走线/焊盘/板边太近的候选点跳过。"""
    segs, boxes = [], []
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            boxes.append((pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY, 0.3))
        else:
            segs.append(((pcbnew.ToMM(t.GetStart().x) - OX, pcbnew.ToMM(t.GetStart().y) - OY),
                         (pcbnew.ToMM(t.GetEnd().x) - OX, pcbnew.ToMM(t.GetEnd().y) - OY), pcbnew.ToMM(t.GetWidth()) / 2))
    pads = []
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            pads.append((pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY, pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY))

    def dseg(p, a, c):
        (x, y), (x1, y1), (x2, y2) = p, a, c
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L))
        return ((x - x1 - u * dx) ** 2 + (y - y1 - u * dy) ** 2) ** 0.5

    cand = [(x + 0.0, y + 0.0) for x in range(4, 64, 6) for y in range(4, 36, 6)] +            [(x + 0.0, y) for x in range(3, 87, 3) for y in (38.5, 72.8)] + [(87.0, y + 0.0) for y in range(6, 44, 4)] +            [(1.0, y + 0.0) for y in range(40, 52, 3)]
    n = 0
    for x, y in cand:
        if any(dseg((x, y), a, c) < w + 0.25 + 0.25 for a, c, w in segs): continue
        if any(x0 - 0.5 < x < x1 + 0.5 and y0 - 0.5 < y < y1 + 0.5 for x0, y0, x1, y1 in pads): continue
        if any(((x - vx) ** 2 + (y - vy) ** 2) ** 0.5 < 0.8 for vx, vy, _ in boxes): continue
        if 21.0 < x < 41.0 and y > 66.0: continue          # 天线禁布区（ESP32-S3 旋转 180°，天线朝板底）
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(MM(0.5)); v.SetDrill(MM(0.3)); v.SetNet(gnd)
        b.Add(v); boxes.append((x, y, 0.25)); n += 1
    print("缝合孔", n)


def prune(b):
    """反复删掉 Freerouting 留下的悬空线头/悬空过孔，直到没有可删的。
    线端“有连接”= 落在同网焊盘内，或落在另一段同网走线（含 T 形中段）/过孔上。过孔要两层都有走线或落在焊盘里才保留（只连一层的多余过孔删掉，走线本身在该点相接）。"""
    pads = [(p.GetNetname(), p) for fp in b.GetFootprints() for p in fp.Pads()]
    def on_pad(net, pt, layer):
        return any(n == net and p.IsOnLayer(layer) and p.HitTest(pt) for n, p in pads)
    def dseg(pt, t):
        ax, ay, bx, by = t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((pt.x - ax) * dx + (pt.y - ay) * dy) / L))
        return ((pt.x - ax - u * dx) ** 2 + (pt.y - ay - u * dy) ** 2) ** 0.5
    removed = 0
    while True:
        tr = list(b.GetTracks()); kill = []
        for t in tr:
            net = t.GetNetname()
            if t.GetClass() == "PCB_VIA":
                if t.IsLocked(): continue
                pt = t.GetPosition()
                n = len({o.GetLayer() for o in tr if o is not t and o.GetClass() != "PCB_VIA" and o.GetNetname() == net and dseg(pt, o) <= o.GetWidth() / 2})
                if n < 2 and not on_pad(net, pt, pcbnew.F_Cu) and not on_pad(net, pt, pcbnew.B_Cu):
                    kill.append(t)
                continue
            if t.IsLocked(): continue
            for pt in (t.GetStart(), t.GetEnd()):
                ok = on_pad(net, pt, t.GetLayer())
                if not ok:
                    for o in tr:
                        if o is t or o.GetNetname() != net: continue
                        if o.GetClass() == "PCB_VIA":
                            if (o.GetPosition() - pt).EuclideanNorm() <= o.GetWidth(pcbnew.F_Cu) / 2: ok = True; break
                        elif o.GetLayer() == t.GetLayer() and dseg(pt, o) <= o.GetWidth() / 2: ok = True; break
                if not ok:
                    kill.append(t); break
        if not kill: break
        for t in kill: b.Remove(t)
        removed += len(kill)
    print("清理悬空线头/过孔", removed)



def manual_fix(b):
    """Freerouting 反复补不上的连接：迷宫布线补上（只在缺的时候补）。"""
    import maze
    b.BuildConnectivity(); conn = b.GetConnectivity()
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    def pad(r, n): return [p for p in fps[r].Pads() if p.GetNumber() == n][0]
    def xy(r, n):
        q = pad(r, n).GetPosition(); return (q.x / 1e6 - OX, q.y / 1e6 - OY, pcbnew.F_Cu)
    def joined(r1, n1, r2, n2):
        # 自己算连通：本网走线/过孔/焊盘按几何接触并查集
        net = pad(r1, n1).GetNetname()
        objs = [t for t in b.GetTracks() if t.GetNetname() == net] + [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net]
        par = list(range(len(objs)))
        def fnd(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i in range(len(objs)):
            for j in range(i + 1, len(objs)):
                for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                    if objs[i].IsOnLayer(L) and objs[j].IsOnLayer(L) and                        objs[i].GetEffectiveShape(L).Collide(objs[j].GetEffectiveShape(L), 0):
                        par[fnd(i)] = fnd(j); break
        ia = next(k for k, o in enumerate(objs) if o is pad(r1, n1) or (o.GetClass() == "PAD" and o.GetParentFootprint().GetReference() == r1 and o.GetNumber() == n1))
        ib = next(k for k, o in enumerate(objs) if o.GetClass() == "PAD" and o.GetParentFootprint().GetReference() == r2 and o.GetNumber() == n2)
        return fnd(ia) == fnd(ib)
    if not joined("U5", "10", "LS1", "2"):
        # U5 11 脚 GND 往上绕的线挡住 10 脚 → 删掉（GND 靠铺铜和 EP 连通）
        for t in list(b.GetTracks()):
            if t.GetNetname() == "GND" and t.GetClass() == "PCB_TRACK":
                ys = (t.GetStart().y / 1e6 - OY, t.GetEnd().y / 1e6 - OY); xs = (t.GetStart().x / 1e6 - OX, t.GetEnd().x / 1e6 - OX)
                if max(ys) < 40.55 and min(ys) > 38.0 and min(xs) > 69.5 and max(xs) < 74.2: b.Remove(t)
        # 喇叭电流 ~0.35A：10 脚先 0.25 垂直引出 0.8mm（0.5 节距引脚间放不下宽线），再用尽量宽的线连到 LS1
        px, py, _ = xy("U5", "10")
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(px, py)); t.SetEnd(P(px, py - 0.8)); t.SetWidth(MM(0.25))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet("SPK_N")); b.Add(t)
        for w in (0.5, 0.4, 0.3):
            if maze.route(b, "SPK_N", (px, py - 0.8, pcbnew.F_Cu), xy("LS1", "2"), (66.0, 36.0, 73.0, 41.5), w=w, relax=0): break
    for args in [(("R4", "2"), ("LED1", "2"), "LED_A", (82.0, 44.5, 88.0, 49.0), 0.25),
                 (("R5", "1"), ("U3", "1"), "VBAT", (6.0, 55.0, 44.0, 67.0), 0.3)]:
        (r1, n1), (r2, n2), net, box, w = args
        b.BuildConnectivity(); conn = b.GetConnectivity()
        if not joined(r1, n1, r2, n2):
            maze.route(b, net, xy(r1, n1), xy(r2, n2), box, w=w)


def finish():
    import pcb_post as PP
    b, nets = build()             # 每次从头重建（不依赖 PCB 文件当前状态），再导入布线
    fanout(b, nets)
    ok = pcbnew.ImportSpecctraSES(b, SES)
    print("import ses", ok)
    prune(b)
    manual_fix(b)
    prune(b)
    for t in list(b.GetTracks()):          # 导入/合并后留下的 <0.05mm 碎线头
        if t.GetClass() == "PCB_TRACK" and t.GetLength() < pcbnew.FromMM(0.05) and not t.IsLocked(): b.Remove(t)
    prune(b)
    PP.chamfer(b)
    b.GetDesignSettings().SetAuxOrigin(P(0, H))      # 坐标文件原点：板左下角
    gnd = b.FindNet("GND")
    full = [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]
    zone(b, [pcbnew.F_Cu], full, gnd); zone(b, [pcbnew.B_Cu], full, gnd)
    if LAYERS == 4:
        zone(b, [pcbnew.In1_Cu], full, gnd); zone(b, [pcbnew.In2_Cu], full, gnd)
    # 小 IC 的 GND 脚只有 1 根散热辐条够不着铺铜 → 这些脚改实心连接
    for fp in b.GetFootprints():
        if fp.GetReference() in ("U2", "U3", "U4", "U5", "J1", "C1"):
            for pd in fp.Pads():
                if pd.GetNetname() == "GND":
                    pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        if fp.GetReference() == "U1":      # U1 自己手焊：GND 脚（1/40）和 EP 用花焊盘，烙铁/热风好上锡；EP 热量走 12 个过孔到背面露铜
            for pd in fp.Pads():
                if pd.GetNetname() == "GND" and pd.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
                    pd.SetLocalThermalSpokeWidthOverride(MM(0.5)); pd.SetThermalGap(MM(0.3))
    PP.stitch(b, OX, OY, W, H, gnd, pitch=4.2)   # V2.0 电池区 6mm 网格 → 4.2mm（密度 ×2），并铺满全板
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    PP.place_refs(b, OX, OY, W, H, extra=[(fps["TP1"], "3V3"), (fps["TP2"], "BAT"), (fps["TP3"], "TX"),
                                          (fps["TP4"], "RX"), (fps["J3"], "PROG G/B/E"), (fps["J1"], "USB")])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    ra = PP.right_angles(b)
    print("剩余直角/锐角拐弯", len(ra), ra[:10])
    pcbnew.SaveBoard(PCB, b)
    fix_models(PCB)
    print("saved", PCB, "tracks", len(b.GetTracks()))


if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]]()
