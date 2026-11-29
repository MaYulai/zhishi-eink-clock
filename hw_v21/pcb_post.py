# -*- coding: utf-8 -*-
"""V2.1 布线后处理（KiCad python）：
  chamfer()      直角/锐角拐弯改 45° 倒角（逐个检查与异网铜的间距，放不下就缩小或跳过）
  stitch()       GND 缝合孔加密（间距 ≥3mm 均匀铺满，只打在上下两层地铜都覆盖的位置）
  clean_silk()   删除伸出板外的封装丝印
  place_refs()   位号/标注自动摆放：在板内、不压任何器件外框/焊盘/其他丝印
"""
import math
import pcbnew

MM = pcbnew.FromMM
TOMM = pcbnew.ToMM


def V(x, y): return pcbnew.VECTOR2I(int(round(x)), int(round(y)))


# ---------------------------------------------------------------- 45° 倒角
def _clear(b, net, layer, a, c, width, clr, skip=()):
    """新线段 a-c 与本层异网铜（走线/过孔/焊盘）间距是否 ≥ clr。"""
    seg = pcbnew.SHAPE_SEGMENT(a, c, width)
    for t in b.GetTracks():
        if t in skip or t.GetNetname() == net: continue
        if t.GetClass() == "PCB_VIA" or t.GetLayer() == layer:
            if t.GetEffectiveShape(layer).Collide(seg, clr): return False
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net and net: continue
            if not p.IsOnLayer(layer): continue
            if p.GetEffectiveShape(layer).Collide(seg, clr): return False
    for z in b.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(layer):
            if z.Outline().Collide(seg, 0): return False
    return True


def chamfer(b, clr=MM(0.16)):
    pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
    done = skipped = 0
    for it in range(4):
        tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
        vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
        ends = {}
        for t in tracks:
            for e, pt in ((0, t.GetStart()), (1, t.GetEnd())):
                ends.setdefault((t.GetLayer(), pt.x, pt.y), []).append((t, e))
        changed = 0
        for (layer, x, y), lst in ends.items():
            if len(lst) != 2: continue
            (t1, e1), (t2, e2) = lst
            if t1.GetNetname() != t2.GetNetname(): continue
            pt = V(x, y)
            if any((v.GetPosition() - pt).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) / 2 for v in vias): continue
            if any(p.IsOnLayer(layer) and p.HitTest(pt) for p in pads): continue
            o1 = t1.GetEnd() if e1 == 0 else t1.GetStart()
            o2 = t2.GetEnd() if e2 == 0 else t2.GetStart()
            d1 = (o1.x - x, o1.y - y); d2 = (o2.x - x, o2.y - y)
            l1 = math.hypot(*d1); l2 = math.hypot(*d2)
            if l1 < 1 or l2 < 1: continue
            cosv = (d1[0] * d2[0] + d1[1] * d2[1]) / (l1 * l2)
            if cosv < -0.2: continue                      # 夹角 >101°（45° 拐弯是 135°）不用处理
            if t1 is t2: continue
            w = min(t1.GetWidth(), t2.GetWidth())
            ok = False
            # 普通倒角；放不下时试“吃掉”整段短线（短线一端在焊盘上时常见：出焊盘就拐 90°）
            tries = [(MM(c), MM(c)) for c in (0.8, 0.6, 0.45, 0.3, 0.2, 0.12)]
            if l1 < 0.7 * l2: tries.append((l1, l1))
            if l2 < 0.7 * l1: tries.append((l2, l2))
            for c1, c2 in tries:
                full1, full2 = abs(c1 - l1) < 1, abs(c2 - l2) < 1
                if not full1 and not full2 and (c1 > 0.45 * l1 or c2 > 0.45 * l2): continue
                A = o1 if full1 else V(x + d1[0] / l1 * c1, y + d1[1] / l1 * c1)
                B = o2 if full2 else V(x + d2[0] / l2 * c2, y + d2[1] / l2 * c2)
                if _clear(b, t1.GetNetname(), layer, A, B, w, clr, skip=(t1, t2)):
                    ok = True; break
            if not ok:
                skipped += 1; continue
            if full1: b.Remove(t1)
            else: (t1.SetStart if e1 == 0 else t1.SetEnd)(A)
            if full2: b.Remove(t2)
            else: (t2.SetStart if e2 == 0 else t2.SetEnd)(B)
            n = pcbnew.PCB_TRACK(b); n.SetStart(A); n.SetEnd(B); n.SetWidth(w); n.SetLayer(layer)
            n.SetNet(t1.GetNet()); n.SetLocked(t1.IsLocked()); b.Add(n)
            done += 1; changed += 1
        if not changed: break
    print(f"45° 倒角 {done} 处，放不下跳过 {skipped} 处")
    return skipped


def right_angles(b):
    """统计剩余的 ≤100° 拐角（不含焊盘/过孔上的连接点），返回坐标列表。"""
    pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    ends = {}
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK": continue
        for e, pt in ((0, t.GetStart()), (1, t.GetEnd())):
            ends.setdefault((t.GetLayer(), pt.x, pt.y), []).append((t, e))
    bad = []
    for (layer, x, y), lst in ends.items():
        if len(lst) != 2: continue
        pt = V(x, y)
        if any((v.GetPosition() - pt).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) / 2 for v in vias): continue
        if any(p.IsOnLayer(layer) and p.HitTest(pt) for p in pads): continue
        (t1, e1), (t2, e2) = lst
        o1 = t1.GetEnd() if e1 == 0 else t1.GetStart(); o2 = t2.GetEnd() if e2 == 0 else t2.GetStart()
        d1 = (o1.x - x, o1.y - y); d2 = (o2.x - x, o2.y - y)
        l1, l2 = math.hypot(*d1), math.hypot(*d2)
        if l1 < 1 or l2 < 1: continue
        if (d1[0] * d2[0] + d1[1] * d2[1]) / (l1 * l2) >= -0.2:
            bad.append((TOMM(x), TOMM(y), t1.GetNetname()))
    return bad


# ---------------------------------------------------------------- 缝合孔
def stitch(b, ox, oy, W, H, gnd, pitch=3.0, step=0.5, exclude=()):
    """候选点按 step 网格扫描，贪心选点：离已有 GND 过孔 ≥pitch、离异网走线/焊盘/板边够远、两层地铜都覆盖。"""
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    zones = {L: [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(L)]
             for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
    rules = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    have = [(TOMM(t.GetPosition().x) - ox, TOMM(t.GetPosition().y) - oy) for t in b.GetTracks()
            if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and p.GetNetname() == "GND":
                have.append((TOMM(p.GetPosition().x) - ox, TOMM(p.GetPosition().y) - oy))
    crt = []
    for fp in b.GetFootprints():
        if fp.GetReference() == "U1": continue     # 模组底下也打地孔（离焊盘 ≥0.5，见下面焊盘检查）
        c = fp.GetCourtyard(pcbnew.F_Cu if False else pcbnew.F_CrtYd)
        if c.OutlineCount():
            crt.append(c)
    padsh = [p.GetEffectiveShape(L) for fp in b.GetFootprints() if fp.GetReference() == "U1" for p in fp.Pads() for L in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(L)]

    def inside_fill(pt):
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not any(all(z.GetFilledPolysList(L).Contains(V(pt.x + dx, pt.y + dy))
                           for dx, dy in ((0, 0), (MM(.35), 0), (-MM(.35), 0), (0, MM(.35)), (0, -MM(.35))))
                       for z in zones[L]):
                return False
        return True

    n = 0
    ny, nx = int(H / step), int(W / step)
    for j in range(1, ny):
        for i in range(1, nx):
            x, y = i * step, j * step
            if x < 0.9 or y < 0.9 or x > W - 0.9 or y > H - 0.9: continue
            if any((x - a) ** 2 + (y - c) ** 2 < pitch * pitch for a, c in have): continue
            if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in exclude): continue
            pt = V(MM(x + ox), MM(y + oy))
            via_shape = pcbnew.SHAPE_CIRCLE(pt, MM(0.25))
            if any(r.Outline().Collide(pt, MM(0.3)) for r in rules): continue
            if any(c.Collide(pt, MM(0.2)) for c in crt): continue
            if any(sh.Collide(pt, MM(0.5) + MM(0.25)) for sh in padsh): continue
            if not inside_fill(pt): continue
            ok = True
            for t in b.GetTracks():
                if t.GetNetname() == "GND": continue
                for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                    if (t.GetClass() == "PCB_VIA" or t.GetLayer() == L) and t.GetEffectiveShape(L).Collide(via_shape, MM(0.25)):
                        ok = False; break
                if not ok: break
            if not ok: continue
            v = pcbnew.PCB_VIA(b); v.SetPosition(pt); v.SetDrill(MM(0.3))
            try: v.SetWidth(MM(0.5))
            except TypeError: v.SetWidth(pcbnew.F_Cu, MM(0.5))
            v.SetNet(gnd); b.Add(v); have.append((x, y)); n += 1
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    print("缝合孔", n, "（GND 过孔总数", len(have), "）")


# ---------------------------------------------------------------- 丝印
def _board_ok(bb, ox, oy, W, H, m=0.4):
    return (TOMM(bb.GetLeft()) - ox >= m and TOMM(bb.GetTop()) - oy >= m and
            TOMM(bb.GetRight()) - ox <= W - m and TOMM(bb.GetBottom()) - oy <= H - m)


def clean_silk(b, ox, oy, W, H):
    n = 0
    for fp in b.GetFootprints():
        for g in list(fp.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and g.GetClass() == "PCB_SHAPE":
                if not _board_ok(g.GetBoundingBox(), ox, oy, W, H, 0.3):
                    fp.Remove(g); n += 1; continue
                sh = g.GetEffectiveShape(g.GetLayer())
                if any(p.GetEffectiveShape(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.F_Mask).Collide(sh, MM(0.1))
                       for f2 in b.GetFootprints() for p in f2.Pads() if p.IsOnLayer(pcbnew.F_Mask) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH):
                    fp.Remove(g); n += 1
    print("删除伸出板边/压焊盘的封装丝印", n)


def _obstacles(b, me=None):
    obs = []
    for fp in b.GetFootprints():
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount():
            obs.append(("crt", fp, c.BBox()))
        for p in fp.Pads():
            bb = p.GetBoundingBox(); bb.Inflate(MM(0.15)); obs.append(("pad", fp, bb))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE":
                bb = g.GetBoundingBox(); bb.Inflate(MM(0.1)); obs.append(("silk", fp, bb))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            bb = d.GetBoundingBox(); bb.Inflate(MM(0.4)); obs.append(("edge", None, bb))
        if d.GetLayer() == pcbnew.F_SilkS:
            bb = d.GetBoundingBox(); bb.Inflate(MM(0.1)); obs.append(("silk", None, bb))
    return obs


def place_refs(b, ox, oy, W, H, extra=()):
    """extra: [(锚点 footprint, 文本)] 额外标注（如 TP 网络名）。返回放不下的列表。"""
    obs = _obstacles(b)
    placed = []          # 已摆好的文字框
    fails = []
    items = [(fp, fp.Reference()) for fp in sorted(b.GetFootprints(), key=lambda f: -f.GetArea())]
    for fp, s in extra:
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); t.SetTextThickness(MM(0.13)); b.Add(t)
        items.append((fp, t))
    for fp, t in items:
        if not t.IsVisible(): continue
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        cb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)
        L, T, R, B = cb.GetLeft(), cb.GetTop(), cb.GetRight(), cb.GetBottom()
        cx, cy = (L + R) // 2, (T + B) // 2
        best = None
        for size in (0.8, 0.65):
            t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.16))
            dims = {}
            for rot in (0, 90):
                t.SetTextAngleDegrees(rot); bb = t.GetBoundingBox(); dims[rot] = (bb.GetWidth(), bb.GetHeight())
            cands = []
            for rot in (0, 90):
                w2, h2 = dims[rot][0] // 2, dims[rot][1] // 2
                for gap in (0.15, 0.5, 1.0, 1.6, 2.2):
                    g = MM(gap)
                    # 沿四条边整段扫描（每 0.4mm 一个点，越靠近边中点越优先）
                    for (x0, y0, x1, y1) in [(L, T - g - h2, R, T - g - h2), (L, B + g + h2, R, B + g + h2),
                                             (L - g - w2, T, L - g - w2, B), (R + g + w2, T, R + g + w2, B)]:
                        n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / MM(0.4)))
                        for k in range(n + 1):
                            f = k / n
                            cands.append((abs(f - 0.5) + gap * 2 + (0.3 if rot else 0), rot,
                                          (int(x0 + (x1 - x0) * f), int(y0 + (y1 - y0) * f))))
            cands.sort(key=lambda k: k[0])
            for _, rot, (px, py) in cands:
                t.SetTextAngleDegrees(rot)
                bb = t.GetBoundingBox()
                t.Move(V(px - (bb.GetLeft() + bb.GetRight()) // 2, py - (bb.GetTop() + bb.GetBottom()) // 2))
                bb = t.GetBoundingBox()
                if not _board_ok(bb, ox, oy, W, H, 0.4): continue
                if any(bb.Intersects(o) for _, _, o in obs): continue
                if any(bb.Intersects(o) for o in placed): continue
                best = bb; break
            if best: break
        if best is None:
            fails.append(fp.GetReference() + ":" + t.GetText()); t.SetVisible(False)
            if t.GetParentFootprint() is None: b.Remove(t)
        else:
            bb = t.GetBoundingBox(); bb.Inflate(MM(0.1)); placed.append(bb)
    print("丝印摆放：放不下而隐藏", fails)
    return fails
