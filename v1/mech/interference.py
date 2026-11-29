# -*- coding: utf-8 -*-
"""装配干涉检查：外壳（前壳/后盖/翻板）vs PCBA 器件、电池、屏。输出重叠体积 > 0.05 mm³ 的项。"""
import os
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
case = {n: cq.importers.importStep(os.path.join(OUT, f"{n}.step")).val() for n in ("front_shell", "back_cover", "flap")}

pcba = cq.importers.importStep(os.path.join(OUT, "pcba.step"))
pcba = pcba.rotate((0, 0, 0), (0, 1, 0), 180).translate((91.5, 78.0, 10.0))
solids = pcba.solids().vals()

def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()

extra = {"电池 603562": box(28.5, 42.0, 2.8, 90.5, 77.0, 9.0),
         "屏 GDEY042T81": box(2.0, 4.0, 10.3, 93.0, 81.0, 11.5),
         "泡棉": box(4.0, 8.0, 10.0, 91.0, 79.0, 10.3)}

items = [(f"PCBA#{i} @({s.Center().x:.1f},{s.Center().y:.1f},{s.Center().z:.1f}) "
          f"bb{s.BoundingBox().xlen:.1f}x{s.BoundingBox().ylen:.1f}x{s.BoundingBox().zlen:.1f}", s) for i, s in enumerate(solids)]
items += list(extra.items())
bad = 0
for cn, c in case.items():
    cb = c.BoundingBox()
    for name, s in items:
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
print("PCBA 实体数", len(solids), "| 干涉项", bad)
