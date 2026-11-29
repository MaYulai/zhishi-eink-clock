# -*- coding: utf-8 -*-
"""整机装配图 / 爆炸图 / 剖面图（VTK 离屏渲染 + PIL 标注），输出 out/views/*.png。
用法：先 gen_case.py，再 python -X utf8 assembly_views.py
位置与 interference.py 一致（v2f：屏/PCB 上移 DY）。PCBA 用 out/pcba.step（KiCad 导出）。"""
import os, math
import cadquery as cq
import vtk
from PIL import Image, ImageDraw, ImageFont
import gen_case as G

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = G.OUT
VIEWS = os.path.join(OUT, "views"); os.makedirs(VIEWS, exist_ok=True)
TMP = os.path.join(VIEWS, "_stl"); os.makedirs(TMP, exist_ok=True)
FONT = "C:/Windows/Fonts/msyh.ttc"
DY = G.DY


def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


# ---------------- 零件（装配坐标） ----------------
P = {}
P["前壳"] = cq.importers.importStep(os.path.join(OUT, "front_shell.step"))
P["后盖"] = cq.importers.importStep(os.path.join(OUT, "back_cover.step"))
P["翻板"] = cq.importers.importStep(os.path.join(OUT, "flap.step"))
P["PCBA"] = cq.importers.importStep(os.path.join(OUT, "pcba.step")).rotate((0, 0, 0), (0, 1, 0), 180).translate((91.5, 78.0 + DY, 10.0))
# 屏：玻璃 + 正面可视区黑框示意
P["墨水屏 4.2寸"] = box(2.0, 4.0 + DY, 10.3, 93.0, 81.0 + DY, 11.5)
P["泡棉双面胶"] = box(4.0, 8.0 + DY, 10.0, 91.0, 79.0 + DY, 10.3)
P["电池 603562"] = box(28.5, 42.0 + DY, 2.8, 90.5, 77.0 + DY, 9.0)
P["喇叭 3020"] = cq.Workplane("XY").workplane(offset=1.5).center(15.0, 57.0 + DY).slot2D(30.0, 20.0, 90).extrude(3.5)   # 跑道形 20x30
# 屏 FPC：根部贴在玻璃背面下沿 → 向下伸出 → 折向背面 → 沿 PCB 背面向上插进 J2（X25,Y14.3）
yb, zf, zb = 2.6, 10.15, 7.6
fpc = (box(39.3, yb, zf - 0.15, 55.3, 4.0 + DY + 2.0, zf)
       .union(cq.Workplane("YZ").workplane(offset=39.3).center(yb + (zf - zb) / 2 * 0 + 0, (zf + zb) / 2)
              .ellipse(0.9, (zf - zb) / 2 + 0.0).ellipse(0.75, (zf - zb) / 2 - 0.15).extrude(16.0)
              .cut(box(39.0, yb, zb - 1, 56, yb + 2, zf + 1)))
       .union(box(18.6, yb, zb - 0.15, 55.3, 14.3 + 2.0, zb)))
P["屏排线 FPC"] = fpc
mag = None
for px, py in ((8.5, 47.0), (79.5, 45.0)):
    c = cq.Workplane("XY").workplane(offset=G.CV_T - 1.0).center(91.5 - px, G.PY0 - py).circle(5.0).extrude(1.0)
    mag = c if mag is None else mag.union(c)
P["磁铁 Φ10 ×2"] = mag

COL = {"前壳": (0.96, 0.96, 0.93), "后盖": (0.85, 0.86, 0.84), "翻板": (0.72, 0.73, 0.71),
       "PCBA": (0.12, 0.45, 0.22), "墨水屏 4.2寸": (0.80, 0.80, 0.76), "泡棉双面胶": (0.15, 0.15, 0.15),
       "电池 603562": (0.25, 0.40, 0.85), "喇叭 3020": (0.2, 0.2, 0.2), "屏排线 FPC": (0.90, 0.55, 0.10),
       "按键顶杆 ×3": (0.95, 0.35, 0.20), "磁铁 Φ10 ×2": (0.65, 0.65, 0.70)}

# 爆炸偏移（沿 Z，正面为 +Z）；FPC 跟屏走
EXP = {"前壳": 78, "按键顶杆 ×3": 58, "墨水屏 4.2寸": 46, "屏排线 FPC": 46, "泡棉双面胶": 34, "PCBA": 20,
       "电池 603562": 6, "喇叭 3020": 6, "磁铁 Φ10 ×2": -4, "后盖": -14, "翻板": -34}


def flap_open(w, deg=G.STOP_DEG):
    return w.rotate((0, G.FL_AX, G.AX_Z), (1, G.FL_AX, G.AX_Z), deg)


def stl(name, w, tag):
    f = os.path.join(TMP, f"{tag}_{abs(hash(name)) % 10**8}.stl")
    cq.exporters.export(w, f, tolerance=0.05, angularTolerance=0.3)
    return f


def render(items, out, az, el, labels=(), parallel=False, zoom=1.15, size=(1600, 1200), title="", side_cam=None, note=""):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for f, col, op in items:
        r = vtk.vtkSTLReader(); r.SetFileName(f)
        n = vtk.vtkPolyDataNormals(); n.SetInputConnection(r.GetOutputPort()); n.SetFeatureAngle(35)
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort())
        a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); a.GetProperty().SetOpacity(op)
        a.GetProperty().SetSpecular(0.15); a.GetProperty().SetSpecularPower(15)
        ren.AddActor(a)
        # 轮廓线
        e = vtk.vtkFeatureEdges(); e.SetInputConnection(r.GetOutputPort()); e.BoundaryEdgesOff(); e.ManifoldEdgesOff()
        e.NonManifoldEdgesOff(); e.FeatureEdgesOn(); e.SetFeatureAngle(40)
        em = vtk.vtkPolyDataMapper(); em.SetInputConnection(e.GetOutputPort()); em.ScalarVisibilityOff()
        ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(0.25, 0.25, 0.25); ea.GetProperty().SetLineWidth(1.0)
        ea.GetProperty().SetOpacity(min(op, 0.6))
        ren.AddActor(ea)
    cam = ren.GetActiveCamera()
    if parallel: cam.ParallelProjectionOn()
    ren.ResetCamera()
    if side_cam:      # 从 +X 看，Z（正面）朝上，Y 向右；side_cam = (y中心, z中心, 半高 mm)
        yc, zc, half = side_cam
        cam.SetFocalPoint(50, yc, zc); cam.SetPosition(400, yc, zc); cam.SetViewUp(0, 0, 1)
        ren.ResetCameraClippingRange(); cam.SetParallelScale(half)
    else:
        cam.SetViewUp(0, 1, 0); cam.Azimuth(az); cam.Elevation(el); cam.OrthogonalizeViewUp()
        ren.ResetCamera(); cam.Zoom(zoom)
    ren.SetTwoSidedLighting(True)
    lk = vtk.vtkLightKit(); lk.AddLightsToRenderer(ren)
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
    win.SetMultiSamples(8); win.Render()
    w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.SetScale(1); w2i.Update()
    png = vtk.vtkPNGWriter(); png.SetFileName(out); png.SetInputConnection(w2i.GetOutputPort()); png.Write()
    # 标注：side=A 自动分左右，文字在两侧竖排、互不重叠，折线引出；side=P 直接写在点旁
    pts = []
    for text, xyz, side in labels:
        c = vtk.vtkCoordinate(); c.SetCoordinateSystemToWorld(); c.SetValue(*xyz)
        x, y = c.GetComputedDisplayValue(ren)
        y = size[1] - y
        if side == "A": side = "L" if x < size[0] / 2 else "R"
        pts.append([text, x, y, side])
    im = Image.open(out).convert("RGB"); d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(FONT, 28); ftt = ImageFont.truetype(FONT, 34); fn = ImageFont.truetype(FONT, 24)
    if title: d.text((30, 20), title, fill=(30, 30, 30), font=ftt)
    if note: d.text((30, size[1] - 50), note, fill=(90, 90, 90), font=fn)
    for sd in ("L", "R"):
        grp = sorted([p for p in pts if p[3] == sd], key=lambda p: p[2])
        ty = 90
        for p in grp:
            ty = max(p[2], ty); p.append(ty); ty += 46
        # 超出底部就整体上推
        over = (grp[-1][4] + 40 - size[1]) if grp else 0
        if over > 0:
            for p in grp: p[4] -= over
    for text, x, y, side, *rest in pts:
        if side in ("L", "R"):
            ty = rest[0]
            w = d.textlength(text, font=ft)
            tx = 40 if side == "L" else size[0] - 40 - w
            ex = tx + w + 12 if side == "L" else tx - 12
            kx = ex + (60 if side == "L" else -60)
            d.line([(x, y), (kx, ty), (ex, ty)], fill=(70, 70, 70), width=2)
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(210, 60, 30))
            d.text((tx, ty - 19), text, fill=(20, 20, 20), font=ft)
        else:     # P：写在点右边；PL：写在点左边
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(210, 60, 30))
            tx = x - 12 - d.textlength(text, font=ft) if side == "PL" else x + 12
            d.text((tx, y - 19), text, fill=(20, 20, 20), font=ft)
    im.save(out)
    print("saved", out)


def anchor(w):
    bb = w.val().BoundingBox() if hasattr(w, "val") else w.BoundingBox()
    return bb


if __name__ == "__main__":
    asm = {}
    for n, w in P.items():
        ww = w
        asm[n] = ww

    # 1. 整机正面 / 背面（翻板打开）
    items = [(stl(n, w, "a"), COL[n], 1.0) for n, w in asm.items() if n in ("前壳", "后盖", "翻板", "墨水屏 4.2寸")]
    render(items, os.path.join(VIEWS, "1_整机_正面.png"), 30, 22, title="知时 V2 整机（外壳 v2i，95.8 × 87.7 × 13）")
    back = dict(asm); back["翻板"] = flap_open(asm["翻板"])
    items = [(stl(n + "o", w, "b"), COL[n], 1.0) for n, w in back.items() if n in ("前壳", "后盖", "翻板")]
    render(items, os.path.join(VIEWS, "2_整机_背面_支架打开.png"), 210, 18, title="背面：翻板支架打开到限位 35°（整机后仰约 19°），翻开后露出 J3 下载口")

    # 2. 爆炸图（正面斜视、背面斜视）
    ex = {n: w.translate((0, 0, EXP[n])) for n, w in asm.items()}
    items = [(stl(n + "e", w, "e"), COL[n], 1.0) for n, w in ex.items()]
    def lab(n, fx, fy, fz, text=None):
        w = ex[n]
        bb = cq.Compound.makeCompound(w.solids().vals()).BoundingBox()
        return (text or n, (bb.xmin + (bb.xmax - bb.xmin) * fx, bb.ymin + (bb.ymax - bb.ymin) * fy,
                            bb.zmin + (bb.zmax - bb.zmin) * fz), "A")
    # 正面右上方看：+X、+Y、+Z 面可见
    labs = [lab("前壳", 0.5, 1.0, 1.0), 
            lab("墨水屏 4.2寸", 0.6, 1.0, 1.0), lab("泡棉双面胶", 0.7, 1.0, 1.0), lab("PCBA", 1.0, 0.35, 1.0),
            lab("屏排线 FPC", 1.0, 0.1, 0.5), lab("喇叭 3020", 1.0, 1.0, 1.0), lab("电池 603562", 1.0, 0.5, 1.0),
            lab("磁铁 Φ10 ×2", 0.9, 0.5, 1.0), lab("后盖", 1.0, 0.15, 0.5)]
    render(items, os.path.join(VIEWS, "3_爆炸图_正面.png"), 62, 24, labels=labs, zoom=1.0, size=(1800, 1400),
           title="爆炸图（从正面右上方看）", note="装配顺序：前壳正面朝下 → 屏上沿先进、斜 10~20° 绕过按键压柱再放平 → 贴泡棉 → 装 PCBA（插着 USB 线对位）→ 排线折进下方 → 按上后盖")
    # 背面左上方看：-X、+Y、-Z 面可见
    labs2 = [lab("前壳", 0.0, 0.6, 0.0), lab("墨水屏 4.2寸", 0.0, 0.8, 0.0), lab("屏排线 FPC", 0.3, 0.0, 0.0),
             lab("PCBA", 0.0, 0.5, 0.0), lab("电池 603562", 0.2, 1.0, 0.0), lab("喇叭 3020", 0.0, 0.6, 0.0),
             lab("后盖", 0.0, 0.3, 0.0), lab("翻板", 0.5, 0.3, 0.0, "翻板支架")]
    render(items, os.path.join(VIEWS, "4_爆炸图_背面.png"), 230, 22, labels=labs2, zoom=1.0, size=(1800, 1400),
           title="爆炸图（从背面左上方看）")

    # 3. 剖面：X=47 剖开（穿过屏排线），从 +X 看，正面朝上、上边沿在右
    cut = box(-5, -5, -5, 47.0, 100, 20)
    sec = {}
    cutv = cut.val()
    for n, w in asm.items():
        keep = []
        for so in w.solids().vals():          # 逐个实体剖切（整块 PCBA 一起剖会丢板身）
            bb = so.BoundingBox()
            if bb.xmin >= 47.0: continue
            if bb.xmax <= 47.0: keep.append(so); continue
            try:
                r = so.intersect(cutv)
                if r.Volume() > 1e-3: keep.append(r); continue
            except Exception:
                pass
            print("剖切失败", n, round(so.Volume(), 1))
        if keep: sec[n] = cq.Workplane().add(cq.Compound.makeCompound(keep))
    items = [(stl(n + "s", w, "s"), COL[n], 1.0) for n, w in sec.items()]
    labs3 = [("前壳", (47, 40, 13.0), "P"), ("墨水屏", (47, 30, 11.2), "P"), ("PCB", (47, 20, 9.5), "P"),
             ("电池", (47, 60, 6), "P"), ("后盖", (47, 30, 0.3), "P"), ("按键压柱", (47, 84.5, 7.0), "PL")]
    render(items, os.path.join(VIEWS, "5_剖面_整体.png"), 0, 0, labels=labs3, parallel=True, size=(1800, 520),
           side_cam=(43.75, 6.5, 13.0), title="剖面 X=47（从右侧看，正面朝上，左端为外壳下沿）")
    labs4 = [("屏（下沿 Y8.3）", (47, 8.3, 11.5), "P"), ("PCB", (47, 12, 9.5), "P"), ("屏排线 FPC", (47, 2.6, 8.8), "P"),
             ("J2 排线座", (47, 14.3, 8.0), "P"), ("前壳底壁", (47, 1.0, 4), "P"), ("后盖", (47, 10, 0.5), "P")]
    render(items, os.path.join(VIEWS, "6_剖面_排线折叠区放大.png"), 0, 0, labels=labs4, parallel=True, size=(1800, 1000),
           side_cam=(12.0, 6.5, 8.5), title="排线折叠区：屏/PCB 下沿到底壁 6.5mm（原 2.2mm）")
