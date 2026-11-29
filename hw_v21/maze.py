# -*- coding: utf-8 -*-
"""小迷宫布线器：Freerouting 补不上的个别连接，在 KiCad 板上按网格 A* 找双层路径（0/45/90°），
逐点检查与异网铜（走线/过孔/焊盘）间距和禁布区，找到后加成走线+过孔。gen_pcb.finish() 里调用。"""
import heapq, math
import pcbnew

MM = pcbnew.FromMM


def route(b, net, a, c, box, ox=100.0, oy=100.0, w=0.25, clr=0.17, step=0.2, via_cost=6.0, layers_start=None, relax=2.5):
    """a/c: (x, y, layer) 板坐标 mm；box: 搜索范围 (x0,y0,x1,y1)。返回 True/False。"""
    netinfo = b.FindNet(net)
    x0, y0, x1, y1 = box
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    LAY = [pcbnew.F_Cu, pcbnew.B_Cu]
    items = {L: [] for L in LAY}
    bb_box = pcbnew.BOX2I(pcbnew.VECTOR2I(MM(x0 + ox - 2), MM(y0 + oy - 2)), pcbnew.VECTOR2L(MM(x1 - x0 + 4), MM(y1 - y0 + 4)))
    for t in b.GetTracks():
        if t.GetNetname() == net or not t.GetBoundingBox().Intersects(bb_box): continue
        for L in LAY:
            if t.GetClass() == "PCB_VIA" or t.GetLayer() == L:
                items[L].append(t.GetEffectiveShape(L))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() == net and net: continue
            if not p.GetBoundingBox().Intersects(bb_box): continue
            for L in LAY:
                if p.IsOnLayer(L) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    items[L].append(p.GetEffectiveShape(L))
    rules = {L: [z.Outline() for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks() and z.IsOnLayer(L)] for L in LAY}
    edges = [d.GetEffectiveShape() for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    rr = MM(w / 2)

    cache = {}
    def free(i, j, li, rad=rr):
        k = (i, j, li, rad)
        if k in cache: return cache[k]
        P = pcbnew.VECTOR2I(MM(x0 + i * step + ox), MM(y0 + j * step + oy))
        L = LAY[li]
        ok = not any(s.Collide(P, MM(clr) + rad) for s in items[L])
        if ok: ok = not any(r.Collide(P, rad) for r in rules[L])
        if ok: ok = not any(e.Collide(P, MM(0.3) + rad) for e in edges)
        cache[k] = ok
        return ok

    def cell(x, y): return int(round((x - x0) / step)), int(round((y - y0) / step))
    si, sj = cell(a[0], a[1]); ti, tj = cell(c[0], c[1])
    sl = [LAY.index(a[2])]; tl = LAY.index(c[2])
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    start = (si, sj, sl[0])
    g = {start: 0}; prev = {}
    import itertools
    cnt = itertools.count()
    pq = [(0, 0, start, None)]
    near = lambda i, j: math.hypot(i - ti, j - tj)
    found = None
    while pq:
        f, _, n, d = heapq.heappop(pq)
        i, j, li = n
        if (i, j, li) == (ti, tj, tl): found = n; break
        base = g[n]
        # 起止点在焊盘上（本网），放宽检查
        for di, dj in dirs:
            m = (i + di, j + dj, li)
            if not (0 <= m[0] < nx and 0 <= m[1] < ny): continue
            if not free(*m) and math.hypot(m[0] - si, m[1] - sj) > relax and near(*m[:2]) > 2.5: continue
            cost = base + math.hypot(di, dj) + (0.4 if d and d != (di, dj) else 0)
            if cost < g.get(m, 1e9):
                g[m] = cost; prev[m] = n
                heapq.heappush(pq, (cost + near(*m[:2]), next(cnt), m, (di, dj)))
        m = (i, j, 1 - li)
        if free(i, j, 1 - li, MM(0.25)) and free(i, j, li, MM(0.25)):
            cost = base + via_cost
            if cost < g.get(m, 1e9):
                g[m] = cost; prev[m] = n
                heapq.heappush(pq, (cost + near(i, j), next(cnt), m, None))
    if not found:
        print(f"  迷宫布线 {net}: 找不到路径"); return False
    path = [found]
    while path[-1] in prev: path.append(prev[path[-1]])
    path.reverse()
    # 合并共线点
    pts = [path[0]]
    for k in range(1, len(path) - 1):
        p0, p1, p2 = pts[-1], path[k], path[k + 1]
        if p1[2] != p0[2] or p2[2] != p1[2]: pts.append(p1); continue
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); d2 = (p2[0] - p1[0], p2[1] - p1[1])
        if d1[0] * d2[1] - d1[1] * d2[0] != 0: pts.append(p1)
    pts.append(path[-1])
    XY = lambda p: pcbnew.VECTOR2I(MM(x0 + p[0] * step + ox), MM(y0 + p[1] * step + oy))
    pts[0] = (pts[0][0], pts[0][1], pts[0][2]); nseg = nvia = 0
    # 真实起止点
    real = {0: pcbnew.VECTOR2I(MM(a[0] + ox), MM(a[1] + oy)), len(pts) - 1: pcbnew.VECTOR2I(MM(c[0] + ox), MM(c[1] + oy))}
    for k in range(len(pts) - 1):
        p, q = pts[k], pts[k + 1]
        A, B = real.get(k, XY(p)), real.get(k + 1, XY(q))
        if p[2] != q[2]:
            v = pcbnew.PCB_VIA(b); v.SetPosition(XY(p)); v.SetDrill(MM(0.3))
            try: v.SetWidth(MM(0.5))
            except TypeError: v.SetWidth(pcbnew.F_Cu, MM(0.5))
            v.SetNet(netinfo); b.Add(v); nvia += 1; continue
        if A == B: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(A); t.SetEnd(B); t.SetWidth(MM(w)); t.SetLayer(LAY[p[2]])
        t.SetNet(netinfo); b.Add(t); nseg += 1
    print(f"  迷宫布线 {net}: {nseg} 段 {nvia} 孔")
    return True
