# -*- coding: utf-8 -*-
"""装配干涉检查：外壳（前壳/后盖/翻板）vs PCBA 器件、电池、屏。输出重叠体积 > 0.05 mm³ 的项。"""
import os
import cadquery as cq
import gen_case as G          # 取 DY（v2f 起屏/PCB 整体上移 DY）

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v21" if os.environ.get("ZHISHI_PCB") == "V21" else "out")   # V2.1 板配套外壳另出到 out_v21
case = {n: cq.importers.importStep(os.path.join(OUT, f"{n}.step")).val() for n in ("front_shell", "back_cover", "flap")}

pcba = cq.importers.importStep(os.path.join(OUT, "pcba.step"))
pcba = pcba.rotate((0, 0, 0), (0, 1, 0), 180).translate((91.5, 78.0 + G.DY, 10.0))
solids = pcba.solids().vals()
# 防呆：PCBA 必须在壳内（2026-11-21 曾因 STEP 原点不对，PCB 落在壳外，干涉检查空跑出 0）。
# KiCad 导出 STEP 要加 --user-origin=100x100mm（板子左上角）
_bb = cq.Compound.makeCompound(solids).BoundingBox()
assert 2 < _bb.xmin and _bb.xmax < 93 and 2 < _bb.ymin and _bb.ymax < 81 + G.DY and 0 < _bb.zmin and _bb.zmax < 13, \
    f"PCBA 不在壳内：x {_bb.xmin:.1f}..{_bb.xmax:.1f} y {_bb.ymin:.1f}..{_bb.ymax:.1f} z {_bb.zmin:.1f}..{_bb.zmax:.1f}，检查 pcba.step 导出原点"

def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()

extra = {"电池 603562": box(28.5, 42.0 + G.DY, 2.8, 90.5, 77.0 + G.DY, 9.0),
         "屏 GDEY042T81": box(2.0, 4.0 + G.DY, 10.3, 93.0, 81.0 + G.DY, 11.5),
         "泡棉": box(4.0, 8.0 + G.DY, 10.0, 91.0, 79.0 + G.DY, 10.3),
         "喇叭 3020": cq.Workplane("XY").workplane(offset=1.5).center(15.0, 57.0 + G.DY).slot2D(30.0, 20.0, 90).extrude(3.5).val(),
         # 屏 FPC 在屏/PCB 下沿外向背面弯折、多余长度折叠的空间（2026-11-28 实测要 ≥6mm）
         "屏FPC弯折区": box(18.6, 2.0, 6.0, 55.8, 4.0 + G.DY, 11.5),
         # PCB 从背面直推到位的通道（只查前壳）
         "PCB装入通道(仅查前壳)": box(3.5, 4.0 + G.DY, -1.0, 91.5, 78.0 + G.DY, 10.0)}

items = [(f"PCBA#{i} @({s.Center().x:.1f},{s.Center().y:.1f},{s.Center().z:.1f}) "
          f"bb{s.BoundingBox().xlen:.1f}x{s.BoundingBox().ylen:.1f}x{s.BoundingBox().zlen:.1f}", s) for i, s in enumerate(solids)]
items += list(extra.items())
bad = 0
for cn, c in case.items():
    cb = c.BoundingBox()
    for name, s in items:
        if name.startswith("PCB装入通道") and cn != "front_shell": continue
        sb = s.BoundingBox()
        if sb.xmax < cb.xmin or sb.xmin > cb.xmax or sb.ymax < cb.ymin or sb.ymin > cb.ymax or sb.zmax < cb.zmin or sb.zmin > cb.zmax:
            continue
        try:
            v = c.intersect(s).Volume()
        except Exception:
            continue
        if v > 0.05:
            bad += 1
            print(f"干涉 {cn:12} × {name}: {v:.2f} mm3")
# 喇叭 vs PCBA / 电池
spk = extra["喇叭 3020"]
for name, s in items:
    if name.startswith(("喇叭", "PCB装入通道")): continue
    try:
        v = spk.intersect(s).Volume()
    except Exception:
        continue
    if v > 0.05:
        bad += 1; print(f"干涉 喇叭 × {name}: {v:.2f} mm3")
# 屏斜装路径（v2g：顶壁有一体按键压柱，屏不能直推）：上沿先进、倾斜 TH 度（下沿朝后），
# A 上沿贴着压柱下方（最高点 ≤ 压柱尖 -0.1）从背面推到前板；B 贴着前板往上滑到位；C 绕上沿放平。逐姿态查前壳干涉。
import math
TH = 20.0
fs = case["front_shell"]
top_rest = 81.0 + G.DY            # 屏上沿静止位置（名义）
nub_tip = G.PY0 + 0.7
def screen_pose(y_edge, z_edge, th):
    s = cq.Workplane("XY").box(91.0, 77.0, 1.2, centered=False).translate((2.0, -77.0, -1.2))   # 上沿前棱在 y=0,z=0
    return s.rotate((0, 0, 0), (1, 0, 0), th).translate((0, y_edge, z_edge)).val()
up = 1.2 * math.sin(math.radians(TH))
poses = [("A", nub_tip - 0.1 - up, z, TH) for z in [x * 0.5 for x in range(-4, 24)]]
poses += [("B", y, G.Z_FRONT_IN, TH) for y in [nub_tip - 0.1 - up + k * 0.25 for k in range(int((top_rest - nub_tip + 0.1 + up) / 0.25) + 1)]]
poses += [("C", top_rest, G.Z_FRONT_IN, th) for th in range(int(TH), -1, -2)]
hit = 0
for ph, y, z, th in poses:
    try:
        v = fs.intersect(screen_pose(y, z, th)).Volume()
    except Exception:
        v = 0
    if v > 0.05:
        hit += 1; print(f"屏斜装 {ph} 姿态 y{y:.2f} z{z:.1f} 倾角{th}°：碰前壳 {v:.2f} mm3")
print(f"屏斜装路径 {len(poses)} 个姿态，碰撞 {hit} 个（倾角 {TH}°，上沿先进）")
bad += hit
print("PCBA 实体数", len(solids), "| 干涉项", bad)
