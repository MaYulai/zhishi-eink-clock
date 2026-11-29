# -*- coding: utf-8 -*-
"""知时 温湿度时钟 外壳（CadQuery）。输出 out/ 下 STEP + STL：前壳、后盖、翻板支架。

坐标（前视）：X 向右，Y 向上，原点在外形左下角；Z 从背面(0)指向正面(13)。
PCB 背视坐标 (px,py) 换算：X = 91.5 - px，Y = PY0 - py（PY0 = 78 + DY）。
厚度堆叠：前板 Z11.5~13 | 屏 10.3~11.5 | 泡棉 10.0~10.3 | PCB 9.0~10.0 | 元件/电池向 -Z | 后盖 0~1.5
"""
import os
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_v21" if os.environ.get("ZHISHI_PCB") == "V21" else "out")   # V2.1 板配套外壳另出到 out_v21
os.makedirs(OUT, exist_ok=True)

# ---------------- 参数 ----------------
# 2026-11-28 v2f：屏/PCB 下沿离底壁从 2.2 加到 6.5（屏 FPC 太长，弯折要 ≥6mm）→ DY=4.3；屏上沿余量 0.2→0.4；
# 两侧余量 0.2→0.4（外形左右各外扩 XG=0.2，原 X 坐标全部不变）；内腔角 R0.8→0.5（屏是直角，装不进）
DY = 4.3
XG = 0.4                         # v2g：两侧余量 0.4→0.6（用户要求再加 0.2）
PY0 = 78.0 + DY                  # PCB py=0（上沿）对应的 Y
W, H, T = 95.0, 83.0 + DY + 0.4, 13.0   # W 是名义宽（实际外形 X -0.4~95.4），H=87.7；屏上沿余量 0.6
R_CORNER = 3.0                   # 2026-11-25：原 6.0 时内腔直角处斜向壁厚仅 0.4mm，打出来四角断开；屏是直角 91x77、离腔壁 0.2，内腔角不能放大，只能减外圆角（R3 → 角部壁厚约 1.6）
WALL = 1.8
FRONT = 1.5                      # 前板厚
Z_FRONT_IN = T - FRONT           # 11.5
CAV_X0, CAV_Y0 = WALL - XG, WALL
CAV_W, CAV_H = W - 2 * WALL + 2 * XG, H - 2 * WALL     # 92.2 x 84.1
WIN = (4.6, 13.9 + DY, 90.4, 78.4 + DY)    # 显示窗 X0,Y0,X1,Y1（按规格书可视区 85.8x64.5）
Z_PCB_BACK = 9.0
POSTS = (5, 24, 50, 82)
V21 = os.environ.get("ZHISHI_PCB") == "V21"   # 配 V2.1 PCB（hw_v21）的外壳

# 后盖
GAP = 0.0                        # 后盖与腔壁不留间隙（v2g：用户实测之前打的都偏松；FDM 实际尺寸本来就会有 0.1 左右的余量）
BUMP_IN = 0.35                   # 卡扣凸点伸进前壳槽（槽深 0.5）的量。v2d 凸点外沿离腔壁还差 0.05，根本没卡上 → 装配松
CV_X0, CV_Y0, CV_X1, CV_Y1 = CAV_X0 + GAP, WALL + GAP, W + XG - WALL - GAP, H - WALL - GAP
CV_T = 1.5
# v2h：后盖 Z 向硬限位（后盖用力按时力走前壳，不经 PCB 压屏）
STOP_TOP = 6.6                   # 顶部：前壳挡块下表面 / 后盖凸台顶面
STOP_TOP_X = ((50.0, 60.0), (84.0, 92.0))
STOP_BOT_X = (9.0, 72.0, 89.0)   # 底部：后盖立柱顶到前壳底部托块下表面 Z_PCB_BACK
# 翻板支架
FL_X0, FL_X1 = 27.5, 67.5        # 40 宽
FL_Y0, FL_AX = 2.3, 38.8 + DY        # 翻板下沿 / 铰轴 Y（轴下移避开电池）
FL_T = 2.0
AX_Z = 1.0                       # 铰轴 Z
REC_D = 2.35                     # 凹槽深（决定 26° 限位）
BOSS_T = 3.1                     # 支架区后盖局部加厚到 3.1


def rbox(x0, y0, x1, y1, z0, z1, r=0.0):
    s = cq.Workplane("XY").workplane(offset=z0).center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0)
    s = s.extrude(z1 - z0)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s


# ======================= 前壳 =======================
def front_shell():
    body = rbox(-XG, 0, W + XG, H, 0, T, R_CORNER)
    body = body.faces(">Z").edges().fillet(1.0)
    cav = rbox(CAV_X0, CAV_Y0, CAV_X0 + CAV_W, CAV_Y0 + CAV_H, -1, Z_FRONT_IN, 0.5)   # 内腔小圆角，屏是直角（R0.5 + 余量 0.4 时屏角离圆角 0.36）
    body = body.cut(cav)
    # 显示窗，正面 0.5 倒角
    win = rbox(*WIN, Z_FRONT_IN - 1, T + 1, 1.0)
    body = body.cut(win)
    body = body.cut(rbox(WIN[0] - 0.5, WIN[1] - 0.5, WIN[2] + 0.5, WIN[3] + 0.5, T - 0.5, T + 1, 1.5))

    # 屏/PCB 下沿托块。避开屏 FPC：根部（粘在玻璃上、在此向背面弯折）X39.3~55.3，宽段+插头 X18.6~55.3
    # （2026-11-23 按规格书第 7 页重量：原 (38,60) 托块正好堵住 FPC 根部弯折处）
    for x0, x1 in [(4, 14), (60, 68), (70, 90)]:
        body = body.union(rbox(x0, WALL - 0.01, x1, 4.0 + DY - 0.2, Z_PCB_BACK, Z_FRONT_IN + 0.01))   # v2g：屏下沿也留 0.2
    # 2026-11-28 v2e：去掉左右侧 PCB 定位筋。屏 91 宽、PCB 87 宽，屏要从背面经过 PCB 所在高度才能到前板，
    # 筋（伸进腔内 1.5）把通道收窄到 88.4，屏过不去。PCB 改靠屏背泡棉胶 + 后盖立柱固定，X 向装配时插着 USB 线对位。

    # v2h：后盖 Z 向硬限位（顶部）——顶壁内侧挡块，后盖凸台顶在其下表面 Z=STOP_TOP。
    # 在屏斜装路径之外（Y>83，Z≤9），避开按键弹片 X5~28、卡扣槽 X34~46/69~81
    for x0, x1 in STOP_TOP_X:
        body = body.union(rbox(x0, PY0 + 0.9, x1, H - WALL + 0.01, STOP_TOP, Z_PCB_BACK))
    # Type-C 开口（左侧壁），外侧沉台让插头胶壳贴近
    yc, zc = 20.0 + DY, Z_PCB_BACK - 1.65
    # 左壁在 Type-C/充电灯处内侧补回 0.2（保持原壁厚，插头插入深度不变；离屏 X2.0 仍有 0.2）
    body = body.union(rbox(CAV_X0 - 0.01, yc - 8.0, WALL, 31.0 + DY + 3.0, 4.1, Z_PCB_BACK + 0.5))   # Z 从 4.1 起，让开后盖加强沿（顶到 Z4.0）
    usb = cq.Workplane("YZ").workplane(offset=-1).center(yc, zc).rect(9.4, 3.8).extrude(WALL + 2).edges("|X").fillet(1.6)
    body = body.cut(usb)
    sink = cq.Workplane("YZ").workplane(offset=-1).center(yc, zc).rect(12.8, 7.0).extrude(1.0 + 1.2).edges("|X").fillet(3.0)
    body = body.cut(sink)
    # 充电灯：左侧壁减薄到 0.6mm 透光
    led = cq.Workplane("YZ").workplane(offset=-1).center(31.0 + DY, Z_PCB_BACK - 0.6).circle(1.3).extrude(1.0 + 1.2)
    body = body.cut(led)

    # 传感器通风栅：右侧壁 5 条 + 底壁 4 条
    for y in (12.5, 15.5, 18.5, 21.5, 24.5):
        y += DY
        body = body.cut(rbox(W - WALL - 1, y - 0.6, W + 2, y + 0.6, 4.0, 10.0))
    for x in (78.5, 81.5, 84.5, 87.5):
        body = body.cut(rbox(x - 0.6, -1, x + 0.6, WALL + 1, 4.0, 10.0))

    # 顶壁一体弹片按键：U 形槽 + 内侧压柱（对准 SW1 设置 X25.5 / SW2 切换 X17.5 / SW3 说话 X9.5，Z≈8）
    # V2.1 板：三键间距 8→7、整体右移（PCB px69/76/83），弹片窄一些（舌宽 5.0，相邻槽间留 0.8 壁）
    keys, so, si = ((22.5, 15.5, 8.5), 3.1, 2.5) if V21 else ((25.5, 17.5, 9.5), 4.3, 3.7)
    for xc in keys:
        slot = (rbox(xc - so, H - WALL - 1, xc + so, H + 1, 4.0, 11.0)
                .cut(rbox(xc - si, H - WALL - 2, xc + si, H + 2, 4.6, 11.1)))
        body = body.cut(slot)
        # 一体压柱，顶到开关按钮（Y = PY0 + 0.7）。v2g 恢复：屏上沿先进、斜着装（≤20°）能绕过压柱，
        # interference.py 的“屏斜装路径”逐姿态验证（v2e/v2f 曾改成盲孔 + 耗材顶杆）
        nub = cq.Workplane("XZ").workplane(offset=-(H - WALL + 0.01)).center(xc, 8.0).circle(1.2).extrude(H - WALL - (PY0 + 0.7))
        body = body.union(nub)
        dot = cq.Workplane("XZ").workplane(offset=-(H + 0.01)).center(xc, 7.5).circle(0.8).extrude(0.4)
        body = body.cut(dot)   # 按键位置凹点

    # 麦克风声孔：右侧壁（前视），对准 MK1（PCB px2.5 py45 → Y33），Φ1.2
    mic = cq.Workplane("YZ").workplane(offset=W - WALL - 1).center(PY0 - 45.0, Z_PCB_BACK - 1.6).circle(0.6).extrude(WALL + 2)
    body = body.cut(mic)

    # 卡扣槽：顶壁/底壁内侧，Z4.8~6.0，深 0.5
    for xc in (40.0, 75.0):
        body = body.cut(rbox(xc - 6, H - WALL - 0.01, xc + 6, H - WALL + 0.5, 4.8, 6.0))
    for xc in (12.0, 65.0):
        body = body.cut(rbox(xc - 6, WALL - 0.5, xc + 6, WALL + 0.01, 4.8, 6.0))

    # 正面下边框 Logo（下沉 0.4，打印时正面朝下）
    body = body.cut(logo(47.5, 6.6 + DY / 2, T - 0.4, T + 1))
    return body


def logo(cx, cy, z0, z1, s=4.4):
    """知时 Logo：雨滴环 + 表针 + “知时”字样，返回实体（用于切出/凸起）。"""
    k = s / 24.0
    ox = cx - (s + 1.2 + 2 * 3.2) / 2      # 图形+字 整体居中
    def P(x, y): return (ox + x * k, cy + (12 - y) * k)
    outer = (cq.Workplane("XY").workplane(offset=z0).moveTo(*P(12, 2.2))
             .spline([P(5.2, 11.5), P(4.2, 15.4)], includeCurrent=True)
             .threePointArc(P(12, 23.2), P(19.8, 15.4)).spline([P(18.8, 11.5), P(12, 2.2)], includeCurrent=True)
             .close().extrude(z1 - z0))
    inner = (cq.Workplane("XY").workplane(offset=z0 - 1).moveTo(*P(12, 5.0))
             .spline([P(7.0, 12.0), P(6.1, 15.4)], includeCurrent=True)
             .threePointArc(P(12, 21.3), P(17.9, 15.4)).spline([P(17.0, 12.0), P(12, 5.0)], includeCurrent=True)
             .close().extrude(z1 - z0 + 2))
    m = outer.cut(inner)
    hand1 = cq.Workplane("XY").workplane(offset=z0).center(*P(12, 13)).rect(1.9 * k, 5.6 * k).extrude(z1 - z0)
    hand2 = (cq.Workplane("XY").workplane(offset=z0).center(*P(13.7, 16.3)).rect(4.0 * k, 1.9 * k).extrude(z1 - z0)
             .rotate((P(13.7, 16.3)[0], P(13.7, 16.3)[1], 0), (P(13.7, 16.3)[0], P(13.7, 16.3)[1], 1), -28))
    m = m.union(hand1).union(hand2)
    txt = (cq.Workplane("XY").workplane(offset=z0).center(ox + s + 1.2 + 3.2, cy)
           .text("知时", 3.4, z1 - z0, font="Microsoft YaHei", fontPath="C:/Windows/Fonts/msyhbd.ttc",
                 kind="bold", halign="center", valign="center", combine=False))
    return m.union(txt)


# ======================= 后盖 =======================
def back_cover():
    c = rbox(CV_X0, CV_Y0, CV_X1, CV_Y1, 0, CV_T, R_CORNER - WALL - GAP)
    c = c.faces("<Z").edges().fillet(0.4)
    # 周边加强沿（内缩 0.3，宽 1.0，高到 Z4），卡扣处断开
    rr = max(R_CORNER - WALL - GAP - 0.3, 0.3)
    rim = (rbox(CV_X0 + 0.3, CV_Y0 + 0.3, CV_X1 - 0.3, CV_Y1 - 0.3, CV_T - 0.01, 4.0, rr)
           .cut(rbox(CV_X0 + 1.3, CV_Y0 + 1.3, CV_X1 - 1.3, CV_Y1 - 1.3, 0, 5, 0.3)))
    c = c.union(rim)
    # 卡扣悬臂（顶/底边），Z 1.5~6.2，凸点伸进前壳槽 BUMP_IN
    for xc, top in [(40.0, True), (75.0, True), (12.0, False), (65.0, False)]:   # v2f：底边 40 → 12，让开屏 FPC 折叠区 X18.6~55.8
        ye = CV_Y1 - 0.3 if top else CV_Y0 + 0.3
        yi = ye - 1.0 if top else ye + 1.0
        c = c.cut(rbox(xc - 6.6, min(ye, yi) - 0.1, xc - 5.4, max(ye, yi) + 0.1, CV_T, 4.1))
        c = c.cut(rbox(xc + 5.4, min(ye, yi) - 0.1, xc + 6.6, max(ye, yi) + 0.1, CV_T, 4.1))
        arm = rbox(xc - 5.2, min(ye, yi), xc + 5.2, max(ye, yi), CV_T - 0.01, 6.2)
        # 凸点截面（YZ）：进槽一侧（+Z，装入时先碰壁）长斜面导入，Z4.9~5.3 全高，背面缓斜面便于撬开
        s = 1 if top else -1
        hb = GAP + 0.3 + BUMP_IN          # 从悬臂外表面算起的凸起高度
        pts = [(ye - s * 0.01, 4.85), (ye + s * hb, 5.15), (ye + s * hb, 5.35), (ye - s * 0.01, 5.95)]
        bump = cq.Workplane("YZ").workplane(offset=xc - 5.0).polyline(pts).close().extrude(10.0)
        c = c.union(arm).union(bump)
    # 压 PCB 的立柱（避开支架区），顶到 PCB 背面 Z9.0（留 0.1）
    for px in POSTS:          # V2：避开 U5/C4/喇叭焊盘 LS1（2026-11-21 干涉检查发现）
        x, y = 91.5 - px, PY0 - 39.5
        c = c.union(cq.Workplane("XY").workplane(offset=CV_T - 0.01).center(x, y).circle(1.5).extrude(Z_PCB_BACK - 0.3 - CV_T))   # v2h：留 0.3，只作后备
    # v2h：左右侧挡板夹住 PCB 两边（各留 0.2），高到 Z9.6（屏在 10.3 以上，碰不到屏）。
    # 让开 Type-C/充电灯及其内壁补厚（左 Y15.8~38.8）、传感器通风栅/麦克风孔（右 Y15~41）
    for x0, x1, segs in ((CV_X0, 3.3, ((9.0, 15.8), (38.8, 81.5))), (91.7, CV_X1, ((9.0, 15.0), (41.0, 81.5)))):
        for y0, y1 in segs:
            c = c.union(rbox(x0, y0, x1, y1, CV_T - 0.01, 9.6))
    # v2h：Z 向硬限位。底部立柱 Φ3 顶到前壳底部托块下表面；顶部凸台顶到前壳顶壁挡块下表面
    for x in STOP_BOT_X:
        c = c.union(cq.Workplane("XY").workplane(offset=CV_T - 0.01).center(x, WALL + 3.7).circle(1.5).extrude(Z_PCB_BACK - CV_T + 0.01))
    for x0, x1 in STOP_TOP_X:
        c = c.union(rbox(x0, PY0 + 1.3, min(x1, CV_X1), CV_Y1, CV_T - 0.01, STOP_TOP))
    # 磁铁窝 Φ10.2 深 1.0（内侧，胶粘）
    for px, py in ((8.5, 47.0), (79.5, 45.0)):
        x, y = 91.5 - px, PY0 - py
        c = c.cut(cq.Workplane("XY").workplane(offset=CV_T - 1.0).center(x, y).circle(5.1).extrude(2))
    # 支架区加厚
    c = c.union(rbox(FL_X0 - 2.3, CV_Y0, FL_X1 + 2.3, FL_AX + 3.0, CV_T - 0.01, BOSS_T, 1.0))
    # 翻板凹槽（下端开口）
    c = c.cut(rbox(FL_X0 - 0.3, CV_Y0 - 1, FL_X1 + 0.3, FL_AX + 1.5, -1, REC_D))
    # 铰轴孔 Φ2.2 + 从背面卡入的 1.7 宽开口
    for xs, xe in ((FL_X0 - 2.0, FL_X0 - 0.2), (FL_X1 + 0.2, FL_X1 + 2.0)):
        hole = cq.Workplane("YZ").workplane(offset=xs).center(FL_AX, AX_Z).circle(1.1).extrude(xe - xs)
        mouth = rbox(xs, FL_AX - 0.85, xe, FL_AX + 0.85, -1, AX_Z)
        c = c.cut(hole).cut(mouth)
    # 下载接口 J3（PCB 1x3 排针孔，px35 py42）：翻板凹槽底开槽 + 导向套直通 PCB，翻开支架即可压排针升级/救砖
    jx, jy = 91.5 - 35.0, PY0 - 42.0
    sleeve = rbox(jx - 4.8, jy - 2.25, jx + 4.8, jy + 2.25, BOSS_T - 0.01, Z_PCB_BACK - 0.5, 0.6)
    c = c.union(sleeve).cut(rbox(jx - 4.0, jy - 1.45, jx + 4.0, jy + 1.45, -1, Z_PCB_BACK, 0.3))
    # 喇叭（3020 腔体喇叭，PCB px66.5~86.5 py6~36 → X5~25 Y42~72）：跑道形定位圈 + 出声槽
    sx0, sx1, sy0, sy1 = 91.5 - 86.5, 91.5 - 66.5, PY0 - 36.0, PY0 - 6.0
    # v2g：喇叭本体是跑道形 20x30（两端半圆），定位圈也做成跑道形：内留 0.25、壁 1.0、高 2.5；
    # 下端（靠 LS1 焊盘 X21.5 Y44.3）开 5mm 口走引线
    scx, scy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    def obround(w, h, z0, z1):
        return cq.Workplane("XY").workplane(offset=z0).center(scx, scy).slot2D(h, w, 90).extrude(z1 - z0)
    ring = obround(20.0 + 0.5 + 2.0, 30.0 + 0.5 + 2.0, CV_T - 0.01, CV_T + 2.5).cut(obround(20.5, 30.5, CV_T - 1, CV_T + 3))
    ring = ring.cut(rbox(scx - 2.5, sy0 - 3, scx + 2.5, sy0 + 3, CV_T, CV_T + 3))
    c = c.union(ring)
    # 出声槽：5 条 1.6 宽 x 20 长、间距 3.5（筋 1.9）。2026-11-25 原 54 个 Φ1.6 小孔间距 2.6，墙 5 圈时孔间墙线重叠、难打
    for i in range(5):
        hx = (sx0 + sx1) / 2 + (i - 2) * 3.5
        c = c.cut(cq.Workplane("XY").workplane(offset=-1).center(hx, (sy0 + sy1) / 2).slot2D(20.0, 1.6, 90).extrude(CV_T + 2))
    # 背面文字
    c = c.cut(cq.Workplane("XY").workplane(offset=-0.01).center(47.5, 62 + DY).text(
        "ZHISHI  V2", 3.0, 0.4, combine=False, halign="center", valign="center").mirror("YZ", (47.5, 0, 0)))
    return c


# ======================= 翻板支架 =======================
def flap():
    L = FL_AX - FL_Y0                 # 轴到下沿 38
    f = rbox(FL_X0, FL_Y0, FL_X1, FL_AX, 0, FL_T)
    top = cq.Workplane("YZ").workplane(offset=FL_X0).center(FL_AX, AX_Z).circle(1.0).extrude(FL_X1 - FL_X0)
    f = f.union(top)
    # 销轴 Φ2.0 两侧各伸 1.6
    for xs in (FL_X0 - 1.6, FL_X1):
        f = f.union(cq.Workplane("YZ").workplane(offset=xs).center(FL_AX, AX_Z).circle(1.0).extrude(1.6))
    # 下沿外侧倒角，方便指甲扳开
    f = f.edges("|X and <Y and <Z").chamfer(0.9)
    # 外表面 Logo 浮雕（凸 0.4 → 改为下沉 0.4，翻板外表面朝下打印更平整）
    f = f.cut(logo((FL_X0 + FL_X1) / 2, 22.0 + DY / 2, -0.01, 0.4, s=10.0).mirror("YZ", ((FL_X0 + FL_X1) / 2, 0, 0)))
    return f


if __name__ == "__main__":
    parts = {"front_shell": front_shell(), "back_cover": back_cover(), "flap": flap()}
    for n, p in parts.items():
        cq.exporters.export(p, os.path.join(OUT, f"{n}.step"))
        cq.exporters.export(p, os.path.join(OUT, f"{n}.stl"), tolerance=0.02, angularTolerance=0.15)
        bb = p.val().BoundingBox()
        print(f"{n:12} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.1f}  体积 {p.val().Volume() / 1000:5.1f} cm3")
    asm = cq.Assembly()
    asm.add(parts["front_shell"], name="front", color=cq.Color(0.95, 0.95, 0.93))
    asm.add(parts["back_cover"], name="back", color=cq.Color(0.9, 0.9, 0.88))
    asm.add(parts["flap"], name="flap", color=cq.Color(0.85, 0.85, 0.83))
    asm.save(os.path.join(OUT, "case_assembly.step"))
