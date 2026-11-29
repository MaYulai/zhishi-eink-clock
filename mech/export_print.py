# -*- coding: utf-8 -*-
"""把 gen_case.py 导出的 STL 摆成打印姿态，写到 out/print/（拓竹切片直接用）。
前壳：绕 X 翻 180°，正面（带 Logo）贴床；后盖：外表面本来就在 z=0；翻板：平移到原点。
用法：python -X utf8 export_print.py   （先跑 gen_case.py）"""
import os, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_v21" if os.environ.get("ZHISHI_PCB") == "V21" else "out")   # V2.1 板配套外壳另出到 out_v21
JOBS = [("front_shell.stl", "1_front_shell_正面朝下.stl", np.diag([1.0, -1.0, -1.0])),
        ("back_cover.stl", "2_back_cover_外表面朝下.stl", np.eye(3)),
        ("flap.stl", "3_flap_外表面朝下.stl", np.eye(3))]


def load(f):
    b = open(f, "rb").read()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def save(f, tri):
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tri), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    rec["n"] = nrm; rec["v"] = tri.reshape(-1, 9)
    with open(f, "wb") as fh:
        fh.write(b"zhishi print".ljust(80, b" ")); fh.write(struct.pack("<I", len(tri))); fh.write(rec.tobytes())


os.makedirs(os.path.join(OUT, "print"), exist_ok=True)
for src, dst, m in JOBS:
    t = load(os.path.join(OUT, src)) @ m.T
    if np.linalg.det(m) < 0:
        t = t[:, ::-1]                     # 镜像变换要反转顶点顺序保持法向朝外（这里都是旋转，det=+1）
    t -= t.reshape(-1, 3).min(0)
    save(os.path.join(OUT, "print", dst), t)
    print(dst, t.reshape(-1, 3).max(0).round(2))
