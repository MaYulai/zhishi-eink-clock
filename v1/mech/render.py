# -*- coding: utf-8 -*-
"""用 VTK 离屏渲染 STL，输出 PNG（检查外形用）。
用法：python -X utf8 render.py out.png 部件1.stl[:颜色] ... --view az,el [--open-flap]"""
import sys, vtk

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = {a.split("=")[0]: a.split("=")[1] if "=" in a else True for a in sys.argv[1:] if a.startswith("--")}
out, files = args[0], args[1:]
az, el = map(float, opts.get("--view", "30,20").split(","))
size = tuple(map(int, opts.get("--size", "1200,900").split(",")))

ren = vtk.vtkRenderer(); ren.SetBackground(0.93, 0.94, 0.93)
for f in files:
    path, _, col = f.partition(":")
    r = vtk.vtkSTLReader(); r.SetFileName(path)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(r.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m)
    c = [float(x) for x in col.split(",")] if col else [0.95, 0.95, 0.92]
    a.GetProperty().SetColor(*c[:3])
    if len(c) > 3: a.GetProperty().SetOpacity(c[3])
    a.GetProperty().SetSpecular(0.2); a.GetProperty().SetSpecularPower(20)
    ren.AddActor(a)
ren.ResetCamera()
cam = ren.GetActiveCamera()
cam.SetViewUp(0, 1, 0); cam.Azimuth(az); cam.Elevation(el); cam.OrthogonalizeViewUp()
ren.ResetCamera(); cam.Zoom(1.25)
light = vtk.vtkLight(); light.SetLightTypeToCameraLight(); light.SetPosition(1, 1, 1); ren.AddLight(light)
win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.AddRenderer(ren); win.SetSize(*size)
win.Render()
w2i = vtk.vtkWindowToImageFilter(); w2i.SetInput(win); w2i.Update()
png = vtk.vtkPNGWriter(); png.SetFileName(out); png.SetInputConnection(w2i.GetOutputPort()); png.Write()
print("saved", out)
