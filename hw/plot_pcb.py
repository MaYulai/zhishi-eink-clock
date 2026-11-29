# -*- coding: utf-8 -*-
"""画 dump_pcb.py 导出的 JSON：红=F.Cu 蓝=B.Cu，橙=焊盘，绿框=器件外框，黑点=过孔。
用法：python plot_pcb.py route/dump.json out.png [x0 y0 x1 y1]"""
import sys, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

d = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]] if len(sys.argv) >= 7 else (0, 0, 88, 74)
S = 18 / (x1 - x0)
fig, ax = plt.subplots(figsize=(18, 18 * (y1 - y0) / (x1 - x0)))
for r, a, b, c, e in d["fps"]:
    ax.add_patch(Rectangle((a, b), c - a, e - b, fc="none", ec="g", lw=.6))
    ax.text(a, b, r, clip_on=True, fontsize=6 if (x1 - x0) > 50 else 9, color="g", weight="bold", va="bottom")
for a, b, c, e, n, f, bk in d["pads"]:
    ax.add_patch(Rectangle((a, b), c - a, e - b, fc="orange", ec="k", lw=.3, alpha=.6))
    if n and (c - a) * (e - b) < 6 and (x1 - x0) < 50:
        ax.text((a + c) / 2, (b + e) / 2, clip_on=True, s=n.replace("EPD_", "")[:7], fontsize=5, ha="center", va="center")
for xa, ya, xb, yb, wd, L, n in d["tracks"]:
    ax.plot([xa, xb], [ya, yb], "r" if L == "F.Cu" else "b", lw=wd * S * 72, alpha=.5, solid_capstyle="round")
for x, y, n in d["vias"]:
    ax.add_patch(Circle((x, y), 0.25, color="k", zorder=5))
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(lw=.2)
plt.savefig(out, dpi=90, bbox_inches="tight")
print(out)
