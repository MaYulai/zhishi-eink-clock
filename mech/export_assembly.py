# -*- coding: utf-8 -*-
"""整机装配 STEP：前壳 + 后盖 + 翻板 + PCBA（KiCad 导出）+ 屏/泡棉/电池/喇叭占位块，都在装配坐标下。
位置与 interference.py 一致。输出 out/zhishi_V2_整机装配.step。
用法：先 gen_case.py、KiCad 导出 out/pcba.step，再 python -X utf8 export_assembly.py"""
import os
import cadquery as cq
import gen_case as G          # 取 DY（v2f 起屏/PCB 整体上移 DY）

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v21" if os.environ.get("ZHISHI_PCB") == "V21" else "out")   # V2.1 板配套外壳另出到 out_v21
C = cq.Color


def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


asm = cq.Assembly(name="ZhiShi_V2")
asm.add(cq.importers.importStep(os.path.join(OUT, "front_shell.step")), name="前壳", color=C(0.95, 0.95, 0.93))
asm.add(cq.importers.importStep(os.path.join(OUT, "back_cover.step")), name="后盖", color=C(0.88, 0.88, 0.86))
asm.add(cq.importers.importStep(os.path.join(OUT, "flap.step")), name="翻板", color=C(0.8, 0.8, 0.78))
pcba = cq.importers.importStep(os.path.join(OUT, "pcba.step")).rotate((0, 0, 0), (0, 1, 0), 180).translate((91.5, 78.0 + G.DY, 10.0))
asm.add(pcba, name="PCBA", color=C(0.1, 0.45, 0.2))
asm.add(box(2.0, 4.0 + G.DY, 10.3, 93.0, 81.0 + G.DY, 11.5), name="屏_GDEY042T81_占位", color=C(0.7, 0.7, 0.7))
asm.add(box(4.0, 8.0 + G.DY, 10.0, 91.0, 79.0 + G.DY, 10.3), name="泡棉_占位", color=C(0.2, 0.2, 0.2))
asm.add(box(28.5, 42.0 + G.DY, 2.8, 90.5, 77.0 + G.DY, 9.0), name="电池_603562_占位", color=C(0.2, 0.3, 0.8))
asm.add(cq.Workplane("XY").workplane(offset=1.5).center(15.0, 57.0 + G.DY).slot2D(30.0, 20.0, 90).extrude(3.5), name="喇叭_3020_占位", color=C(0.15, 0.15, 0.15))
p = os.path.join(OUT, "zhishi_V2_整机装配.step")
asm.save(p)
print(p, os.path.getsize(p) // 1024, "KB")
