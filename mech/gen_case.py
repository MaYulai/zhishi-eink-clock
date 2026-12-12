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
# 底边卡扣 (中心X, 半宽)。v2f：底边 40 → 12，让开屏 FPC 折叠区 X18.6~55.8。
# v2i：右侧 65 → 73、半宽 5.2 → 4.0：原位置被翻板凹槽（X27.2~67.8，深到 Z2.35）切掉了悬臂根部 X59.8~67.8，
# 悬臂只剩 2.4mm 宽的根连着；73 处让开凹槽，也让开底壁通风栅（X77.9 起）
BOT_SNAPS = ((12.0, 5.2), (73.0, 4.0))
# v2j（2026-12-11 用户）：左右两侧也加卡扣，形状同上下。(中心Y, 半宽)，左右相同。
# 让开左侧 Type-C/充电灯补厚（到 Y38.3）、右侧通风栅和麦克风孔（到 Y38）、顶部限位凸台（Y83.6 起）
SIDE_SNAPS = ((47.0, 5.2), (73.0, 5.2))
USB_FLOOR = 1.2                  # v2j：Type-C 开口处底板厚，原 0.6 打印出来就断；只能往外加（内侧离屏 0.2）
SPK_WIRE = 7.0                   # v2j：喇叭圈两端出线口宽，原 5
# v2h：后盖 Z 向硬限位（后盖用力按时力走前壳，不经 PCB 压屏）
STOP_TOP = 6.6                   # 顶部：前壳挡块下表面 / 后盖凸台顶面
STOP_TOP_X = ((50.0, 60.0), (84.0, 92.0))
STOP_BOT_X = (9.0, 72.0, 89.0)   # 底部：后盖立柱顶到前壳底部托块下表面 Z_PCB_BACK
# 翻板支架
# v2i（2026-11-29 用户：支架短、支起来不方便；嵌入后壳太浅装不牢）：
#  - 下沿从 Y2.3 延到 Y0.2，与外框底面齐平，前壳底壁对应处开避让口（另留 0.8 指甲槽）
#  - 铰轴从 Z1.0 加深到 Z1.6：卡入开口的导入段从 0.3 长到约 0.9，FDM 精度差也卡得住；翻板整体下沉 0.6
#  - 加真正的限位：v2h 及以前实测（flap_angle 仿真）翻板能一直转到约 115° 才碰到，没有任何止挡，
#    角度全靠铰链摩擦。现在翻板铰轴上方加一段楔形尾巴，打开到 STOP_DEG 时尾巴斜面整面贴住凹槽底。
FL_X0, FL_X1 = 27.5, 67.5        # 40 宽
FL_Y0, FL_AX = 0.2, 38.8 + DY    # 翻板下沿 / 铰轴 Y（轴下移避开电池）
FL_T = 1.6                       # v2j：2.0 → 1.6
AX_Z = 1.6                       # 铰轴 Z（翻板外表面 = AX_Z-1 = Z0.6，和 Φ2 销下沿齐平，打印时都贴床；翻板 Z0.6~2.2）
REC_D = 2.95                     # 铰轴段凹槽深：Φ2 销筒顶 Z2.6 以上留 0.35，限位尾巴也顶在这个面
REC_B = 2.4                      # v2j：翻板本体段凹槽深（翻板上表面 Z2.2 以上留 0.2），前壳避让也只挖到这里
REC_STEP = 1.6                   # 铰轴下方多远处由 REC_D 变浅到 REC_B
BOSS_T = 4.2                     # 支架区后盖局部加厚 3.7 → 4.2（凹槽底：本体段 1.8、铰轴段 1.25；v2i 都是 0.75）
STOP_DEG = 35.0                  # 打开限位角 → 整机后仰约 19°
TAIL = 2.0                       # 限位尾巴伸过铰轴的长度（再长凹槽就碰电池 Y46.3）
MOUTH_W = 1.7                    # 铰轴卡入开口宽（销 Φ2.0）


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
    body = body.union(rbox(CAV_X0 - 0.01, yc - 8.0, WALL, 31.0 + DY + 3.0, 4.1, Z_FRONT_IN + 0.01))   # Z 从 4.1 起，让开后盖加强沿（顶到 Z4.0）
    usb = cq.Workplane("YZ").workplane(offset=-1).center(yc, zc).rect(9.4, 3.8).extrude(WALL + 2).edges("|X").fillet(1.6)
    body = body.cut(usb)
    sink = cq.Workplane("YZ").workplane(offset=-1).center(yc, zc).rect(12.8, 6.6).extrude(1.0 + WALL - USB_FLOOR).edges("|X").fillet(3.0)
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
    for xc, hw in BOT_SNAPS:
        body = body.cut(rbox(xc - hw - 0.8, WALL - 0.5, xc + hw + 0.8, WALL + 0.01, 4.8, 6.0))

    for yc, hw in SIDE_SNAPS:                  # v2j：左右壁卡扣槽
        body = body.cut(rbox(CAV_X0 - 0.5, yc - hw - 0.8, CAV_X0 + 0.01, yc + hw + 0.8, 4.8, 6.0))
        body = body.cut(rbox(CAV_X0 + CAV_W - 0.01, yc - hw - 0.8, CAV_X0 + CAV_W + 0.5, yc + hw + 0.8, 4.8, 6.0))

    # v2i：底壁给翻板下端让位（翻板下沿与外框底面齐平）。v2j：只挖到凹槽同深，指甲槽改在翻板下沿中间
    body = body.cut(rbox(FL_X0 - 0.3, -1, FL_X1 + 0.3, WALL + 0.01, -1, REC_B))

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
    for xc, top, hw in [(40.0, True, 5.2), (75.0, True, 5.2)] + [(x, False, h) for x, h in BOT_SNAPS]:
        ye = CV_Y1 - 0.3 if top else CV_Y0 + 0.3
        yi = ye - 1.0 if top else ye + 1.0
        c = c.cut(rbox(xc - hw - 1.4, min(ye, yi) - 0.1, xc - hw - 0.2, max(ye, yi) + 0.1, CV_T, 4.1))
        c = c.cut(rbox(xc + hw + 0.2, min(ye, yi) - 0.1, xc + hw + 1.4, max(ye, yi) + 0.1, CV_T, 4.1))
        arm = rbox(xc - hw, min(ye, yi), xc + hw, max(ye, yi), CV_T - 0.01, 6.2)
        # 凸点截面（YZ）：进槽一侧（+Z，装入时先碰壁）长斜面导入，Z4.9~5.3 全高，背面缓斜面便于撬开
        s = 1 if top else -1
        hb = GAP + 0.3 + BUMP_IN          # 从悬臂外表面算起的凸起高度
        pts = [(ye - s * 0.01, 4.85), (ye + s * hb, 5.15), (ye + s * hb, 5.35), (ye - s * 0.01, 5.95)]
        bump = cq.Workplane("YZ").workplane(offset=xc - hw + 0.2).polyline(pts).close().extrude(2 * hw - 0.4)
        c = c.union(arm).union(bump)
    # 压 PCB 的立柱（避开支架区），顶到 PCB 背面 Z9.0（留 0.1）
    for px in POSTS:          # V2：避开 U5/C4/喇叭焊盘 LS1（2026-11-21 干涉检查发现）
        x, y = 91.5 - px, PY0 - 39.5
        c = c.union(cq.Workplane("XY").workplane(offset=CV_T - 0.01).center(x, y).circle(1.5).extrude(Z_PCB_BACK - 0.3 - CV_T))   # v2h：留 0.3，只作后备
    # v2h：左右侧挡板夹住 PCB 两边（各留 0.2），高到 Z9.6（屏在 10.3 以上，碰不到屏）。
    # v2j：中段只留两个侧卡扣之间的 Y53.6~66.4（其余只剩 2mm 宽的细柱，易断，去掉）
    # 让开 Type-C/充电灯及其内壁补厚（左 Y15.8~38.8）、传感器通风栅/麦克风孔（右 Y15~41）
    for x0, x1, segs in ((CV_X0, 3.3, ((9.0, 15.8), (53.6, 66.4))), (91.7, CV_X1, ((9.0, 15.0), (53.6, 66.4)))):
        for y0, y1 in segs:
            c = c.union(rbox(x0, y0, x1, y1, CV_T - 0.01, 9.6))
    # v2j：左右卡扣悬臂（截面同上下边），所在段的挡板和加强沿断开
    for side in (-1, 1):
        xw = CV_X0 if side < 0 else CV_X1             # 腔壁 X
        xe, xi = xw - side * 0.3, xw - side * 1.3     # 悬臂外/内面
        hb = GAP + 0.3 + BUMP_IN
        for yc, hw in SIDE_SNAPS:
            c = c.cut(rbox(min(xw + side, xw - side * 2.2), yc - hw - 1.2, max(xw + side, xw - side * 2.2), yc + hw + 1.2, CV_T, 10.0))
            arm = rbox(min(xe, xi), yc - hw, max(xe, xi), yc + hw, CV_T - 0.01, 6.2)
            pts = [(xe - side * 0.01, 4.85), (xe + side * hb, 5.15), (xe + side * hb, 5.35), (xe - side * 0.01, 5.95)]
            bump = cq.Workplane("XZ").workplane(offset=-(yc + hw - 0.2)).polyline(pts).close().extrude(2 * hw - 0.4)
            c = c.union(arm).union(bump)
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
    # 翻板凹槽（下端开口），上端要容下限位尾巴（打开时尾巴往 +Y 最多到 FL_AX+2.1）
    c = c.cut(rbox(FL_X0 - 0.3, CV_Y0 - 1, FL_X1 + 0.3, FL_AX + TAIL + 0.4, -1, REC_B))
    c = c.cut(rbox(FL_X0 - 0.3, FL_AX - REC_STEP, FL_X1 + 0.3, FL_AX + TAIL + 0.4, -1, REC_D))
    # 铰轴孔 Φ2.2 + 从背面卡入的开口（比销细 0.3，导入段长约 0.9）
    for xs, xe in ((FL_X0 - 2.0, FL_X0 - 0.2), (FL_X1 + 0.2, FL_X1 + 2.0)):
        hole = cq.Workplane("YZ").workplane(offset=xs).center(FL_AX, AX_Z).circle(1.1).extrude(xe - xs)
        mouth = rbox(xs, FL_AX - MOUTH_W / 2, xe, FL_AX + MOUTH_W / 2, -1, AX_Z)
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
    # v2i（用户：上下都能出线、最好能把喇叭夹住）：两端都开 5mm 出线口；圈加高到喇叭顶面以上 0.6（喇叭厚 3.5），
    # 两条直边内侧各 2 个卡爪（伸进 0.5，比圈内余量多 0.25），上沿 45° 导入斜面，按下去“咔”一声卡住喇叭边
    SPK_T = 3.5
    ring_top = CV_T + SPK_T + 0.6
    ring = obround(20.0 + 0.5 + 2.0, 30.0 + 0.5 + 2.0, CV_T - 0.01, ring_top).cut(obround(20.5, 30.5, CV_T - 1, ring_top + 1))
    for yy in (sy0, sy1):
        ring = ring.cut(rbox(scx - SPK_WIRE / 2, yy - 3, scx + SPK_WIRE / 2, yy + 3, CV_T, ring_top + 1))
    c = c.union(ring)
    zl = CV_T + SPK_T + 0.05                          # 卡爪下表面：喇叭顶面上方 0.05
    for side in (-1, 1):
        xw = scx + side * 10.25                       # 圈内壁 X
        for yy in (scy - 3.0, scy + 3.0):               # 直边只有 ±5（30x20 跑道两端 R10）
            # 截面（XZ）：内壁处从 zl 起，伸进 0.5 后 45° 斜回到圈顶
            pts = [(xw + side * 0.01, zl), (xw - side * 0.5, zl), (xw - side * 0.5, zl + 0.05), (xw + side * 0.01, ring_top)]
            claw = cq.Workplane("XZ").workplane(offset=-(yy + 1.8)).polyline(pts).close().extrude(3.6)
            c = c.union(claw)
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
    import math
    z0 = AX_Z - 1.0                  # 翻板外表面 Z0.6
    f = rbox(FL_X0, FL_Y0, FL_X1, FL_AX, z0, z0 + FL_T)
    # 限位尾巴（铰轴上方 TAIL 长）：上表面是斜面 sin(θs)·u + cos(θs)·w = h，打开到 θs 时整面贴住凹槽底
    # （u = Y-FL_AX，w = Z-AX_Z，h = 凹槽底到轴 = REC_D-AX_Z；0~θs 之间尾巴上任一点都不超过 h，到 θs 正好碰上）
    th = math.radians(STOP_DEG)
    h = REC_D - AX_Z
    u0 = (h - 1.0 * math.cos(th)) / math.sin(th)          # 斜面与销筒顶高度的交线
    wt = (h - TAIL * math.sin(th)) / math.cos(th)               # 尾端斜面高度
    tail = (cq.Workplane("YZ").workplane(offset=FL_X0 + 0.5)
            .polyline([(FL_AX, AX_Z - 1), (FL_AX + TAIL, AX_Z - 1), (FL_AX + TAIL, AX_Z + wt),
                       (FL_AX + u0, AX_Z + 1), (FL_AX, AX_Z + 1)]).close().extrude(FL_X1 - FL_X0 - 1.0))
    f = f.union(tail)
    top = cq.Workplane("YZ").workplane(offset=FL_X0).center(FL_AX, AX_Z).circle(1.0).extrude(FL_X1 - FL_X0)
    f = f.union(top)
    # 销轴 Φ2.0 两侧各伸 1.6
    for xs in (FL_X0 - 1.6, FL_X1):
        f = f.union(cq.Workplane("YZ").workplane(offset=xs).center(FL_AX, AX_Z).circle(1.0).extrude(1.6))
    # 下沿外侧小倒角；内侧中间挖 16 宽、深 0.8 的指甲槽（前壳不再为指甲多挖）
    f = f.edges("|X and <Y and <Z").chamfer(0.4)
    xm = (FL_X0 + FL_X1) / 2
    f = f.cut(rbox(xm - 8, FL_Y0 - 1, xm + 8, FL_Y0 + 1.8, z0 + FL_T - 0.8, z0 + FL_T + 1))
    # 外表面 Logo 浮雕（凸 0.4 → 改为下沉 0.4，翻板外表面朝下打印更平整）
    f = f.cut(logo((FL_X0 + FL_X1) / 2, 22.0 + DY / 2, z0 - 0.01, z0 + 0.4, s=10.0).mirror("YZ", ((FL_X0 + FL_X1) / 2, 0, 0)))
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
