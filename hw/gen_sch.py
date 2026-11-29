# -*- coding: utf-8 -*-
"""由 design.py 生成 KiCad 原理图 thermo_clock.kicad_sch（按功能块手工布局、画导线；跨块信号用网络标签）。
用法：python -X utf8 gen_sch.py   然后 kicad-cli 做 ERC、导出 PDF 和网表做核对。"""
import os, re, uuid
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "thermo_clock.kicad_sch")
G = 1.27


# ---------------- 简易 S 表达式解析 ----------------
def tokenize(s):
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            yield c; i += 1
        elif c == '"':
            j = i + 1; buf = []
            while s[j] != '"':
                if s[j] == "\\": buf.append(s[j:j + 2]); j += 2
                else: buf.append(s[j]); j += 1
            yield '"' + "".join(buf) + '"'; i = j + 1
        else:
            j = i
            while j < n and s[j] not in ' \t\r\n()"': j += 1
            yield s[i:j]; i = j


def parse(s):
    stack = [[]]
    for t in tokenize(s):
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if not any(isinstance(e, list) for e in x):
        return "(" + " ".join(x) + ")"
    pad = "\n" + "\t" * (ind + 1)
    return "(" + " ".join(e for e in x if not isinstance(e, list)) + "".join(
        pad + dump(e, ind + 1) for e in x if isinstance(e, list)) + ")"


def unq(t): return t[1:-1] if t.startswith('"') else t


_libs = {}


def lib_symbol(lib, name):
    path = {"Device": f"{D.KI}/symbols/Device.kicad_sym", "Connector": f"{D.KI}/symbols/Connector.kicad_sym",
            "Connector_Generic": f"{D.KI}/symbols/Connector_Generic.kicad_sym",
            "power": f"{D.KI}/symbols/power.kicad_sym", "lcsc": os.path.join(HERE, D.LCSC_SYM)}[lib]
    if path not in _libs:
        tree = parse(open(path, encoding="utf-8").read())
        _libs[path] = {unq(e[1]): e for e in tree if isinstance(e, list) and e[0] == "symbol"}
    sym = _libs[path][name]
    assert not any(isinstance(e, list) and e[0] == "extends" for e in sym), name
    return sym


def pins_of(sym):
    out = {}
    def walk(x):
        for e in x:
            if isinstance(e, list):
                if e[0] == "pin":
                    at = next(a for a in e if isinstance(a, list) and a[0] == "at")
                    num = next(a for a in e if isinstance(a, list) and a[0] == "number")
                    out[unq(num[1])] = (float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0)
                elif e[0] == "symbol":
                    walk(e)
    walk(sym)
    return out


def bbox(sym):
    xs, ys = [], []
    for (x, y, a) in pins_of(sym).values():
        xs.append(x); ys.append(y)
    def walk(t):
        for e in t:
            if isinstance(e, list):
                if e[0] in ("start", "end", "xy", "center"):
                    try: xs.append(float(e[1])); ys.append(float(e[2]))
                    except Exception: pass
                walk(e)
    walk(sym)
    return min(xs), max(xs), min(ys), max(ys)


def U(): return str(uuid.uuid4())


def snap(v): return round(round(v / G) * G, 4)


# ---------------- 生成（手工布局 + 导线） ----------------
# 坐标单位 h = 1.27 mm（半格），全部整数，屏幕坐标 y 向下。
# 符号库坐标 y 向上；pt = (sx + x', sy - y')，x'/y' 为旋转（逆时针）/镜像后的库坐标。
H = 1.27
PAPER = "A3"

FOVR = {}        # ref -> 字段位置覆盖
placed = {}      # ref -> dict(x, y, rot, mirror, part)
segs = []        # [(p1, p2, net)]
labels = []      # [(net, pt, dir)]
powers = []      # [(net, pt, dir)]
flags = []       # [(net, pt)]
titles = []      # [(text, pt)]
notes = []       # [(text, pt)]


def lib_h(sym):
    return {n: (round(x / H), round(y / H), a) for n, (x, y, a) in pins_of(sym).items()}


def xf(x, y, rot, mirror):
    if mirror == "x":          # 上下翻转
        y = -y
    elif mirror:               # 左右翻转（mirror y）
        x = -x
    for _ in range((rot // 90) % 4):
        x, y = -y, x
    return x, y


def place(ref, x, y, rot=0, mirror=False):
    placed[ref] = dict(x=x, y=y, rot=rot, mirror=mirror)


def P(ref, pin):
    q = placed[ref]
    p = PARTS[ref]
    lx, ly, _ = lib_h(lib_symbol(*p["sym"]))[pin]
    tx, ty = xf(lx, ly, q["rot"], q["mirror"])
    return (q["x"] + tx, q["y"] - ty)


def w(net, *pts):
    pts = [P(*p) if isinstance(p[0], str) else p for p in pts]
    for a, b in zip(pts, pts[1:]):
        assert a[0] == b[0] or a[1] == b[1], (net, a, b)
        if a != b:
            segs.append((a, b, net))


def lab(net, pt, d):
    labels.append((net, P(*pt) if isinstance(pt[0], str) else pt, d))


def pwr(net, pt, d=None):
    pt = P(*pt) if isinstance(pt[0], str) else pt
    powers.append((net, pt, d or ("D" if net == "GND" else "U")))


# ================= 布局 =================
def layout():
    G = "GND"
    # ---------- USB 输入与充电 ----------
    titles.append(("USB 输入与锂电充电（TP4054，300mA）", (12, 24)))
    place("J1", 30, 45, 0, mirror=True)
    w("USB_DN", ("J1", "B7"), (41, 42)); w("USB_DN", (37, 42), (37, 46), ("J1", "A7")); lab("USB_DN", (41, 42), "R")
    w("USB_DP", ("J1", "A6"), (39, 44), (39, 48)); w("USB_DP", ("J1", "B6"), (41, 48)); lab("USB_DP", (41, 48), "R")
    place("R1", 60, 40, 90); w("CC1", ("J1", "A5"), ("R1", "1")); w(G, ("R1", "2"), (65, 40)); pwr(G, (65, 40))
    place("R2", 60, 52, 90); w("CC2", ("J1", "B5"), ("R2", "1")); w(G, ("R2", "2"), (65, 52)); pwr(G, (65, 52))
    w(G, ("J1", "A1B12"), (40, 34)); pwr(G, (40, 34), "R")
    w(G, ("J1", "B1A12"), (40, 56)); pwr(G, (40, 56))
    w(G, ("J1", "13"), (19, 34), (19, 56), ("J1", "14")); pwr(G, (19, 56)); flags.append((G, (19, 34)))
    w("VBUS", ("J1", "B4A9"), (44, 54)); pwr("VBUS", (44, 54), "U")
    place("U4", 100, 40, 180)
    w("VBUS", ("J1", "A4B9"), (88, 36), (88, 38), ("U4", "4")); flags.append(("VBUS", (70, 36))); pwr("VBUS", (84, 36))
    place("C1", 78, 39); pwr(G, ("C1", "2"))
    place("R3", 86, 45); w("PROG", ("U4", "5"), ("R3", "1")); pwr(G, ("R3", "2"))
    w(G, ("U4", "2"), (114, 40)); pwr(G, (114, 40))
    place("LED1", 117, 53); place("R4", 126, 53, 270)
    w("CHRG", ("U4", "1"), (111, 42), (111, 53), ("LED1", "1"))
    w("LED_A", ("LED1", "2"), ("R4", "2"))
    w("VBUS", ("R4", "1"), (131, 53)); pwr("VBUS", (131, 53))
    place("C2", 124, 41); pwr(G, ("C2", "2"))
    place("BT1", 144, 38); FOVR["BT1"] = [(146, 36.6, "left"), (146, 41.6, "left")]
    w("VBAT", ("U4", "3"), ("BT1", "1")); pwr("VBAT", (132, 38)); flags.append(("VBAT", (118, 38)))
    w(G, ("BT1", "2"), (137, 40)); pwr(G, (137, 40))

    # ---------- 3.3V LDO 与电池电压采样 ----------
    titles.append(("3.3V 电源（RT9080，Iq 2µA）、电池电压采样、USB 插入检测", (164, 24)))
    place("U3", 192, 40)
    w("VBAT", (162, 38), ("U3", "1")); pwr("VBAT", (162, 38))
    place("C3", 169, 41); pwr(G, ("C3", "2"))
    w("VBAT", ("U3", "3"), (179, 42), (179, 38))
    w(G, ("U3", "2"), (183, 40)); pwr(G, (183, 40), "L")
    w("3V3", ("U3", "5"), (226, 38)); pwr("3V3", (226, 38)); flags.append(("3V3", (202, 38)))
    for ref, x in (("C4", 206), ("C5", 213), ("C6", 220)):
        place(ref, x, 41); pwr(G, (ref, "2"))
    place("R5", 236, 33); place("R6", 236, 43); place("C7", 244, 41)
    pwr("VBAT", ("R5", "1"))
    w("VBAT_ADC", ("R5", "2"), ("R6", "1")); w("VBAT_ADC", (236, 38), (250, 38)); lab("VBAT_ADC", (250, 38), "R")
    pwr(G, ("R6", "2")); pwr(G, ("C7", "2"))
    place("R17", 264, 33); place("R18", 264, 43)
    pwr("VBUS", ("R17", "1"))
    w("VBUS_DET", ("R17", "2"), ("R18", "1")); w("VBUS_DET", (264, 38), (272, 38)); lab("VBUS_DET", (272, 38), "R")
    pwr(G, ("R18", "2"))

    # ---------- ESP32-S3 ----------
    titles.append(("主控 ESP32-S3-WROOM-1-N16R8（8MB PSRAM 跑唤醒词；32.768k 晶振供深睡计时）", (8, 96)))
    place("U1", 60, 130)
    w(G, ("U1", "1"), (41, 121)); pwr(G, (41, 121), "L")
    w("3V3", ("U1", "2"), (34, 123)); pwr("3V3", (34, 123))
    # EN：10k 上拉 + 1uF
    place("R7", 28, 122); place("C8", 16, 128)
    w("EN", ("U1", "3"), (10, 125)); lab("EN", (10, 125), "L")
    pwr("3V3", ("R7", "1")); pwr(G, ("C8", "2"))
    # 32.768k 晶振（IO15/IO16）
    place("Y1", 17, 143); place("C9", 13, 150); place("C10", 21, 150)
    w("XTAL32_P", ("U1", "8"), (13, 135), ("C9", "1"))
    w("XTAL32_N", ("U1", "9"), (21, 137), ("C10", "1"))
    pwr(G, ("C9", "2")); pwr(G, ("C10", "2"))
    for pin, net in (("5", "EPD_MOSI"), ("6", "EPD_SCK"), ("7", "EPD_CS"), ("10", "EPD_DC"),
                     ("11", "EPD_RST"), ("12", "EPD_BUSY"), ("13", "USB_DN"), ("14", "USB_DP")):
        a = P("U1", pin); w(net, a, (a[0] - 4, a[1])); lab(net, (a[0] - 4, a[1]), "L")
    # 右侧
    w(G, ("U1", "41"), (79, 118), (79, 121), ("U1", "40")); pwr(G, (79, 120), "R")
    for pin, net in (("39", "VBAT_ADC"), ("38", "VBUS_DET"), ("37", "TXD0"), ("36", "RXD0"), ("27", "BOOT")):
        a = P("U1", pin); w(net, a, (a[0] + 4, a[1])); lab(net, (a[0] + 4, a[1]), "R")
    # 底边：功放 I2S、三个按键、I2C
    for pin, net in (("17", "AMP_SD"), ("18", "I2S_BCLK"), ("19", "I2S_LRCLK"), ("20", "I2S_DIN"), ("21", "KEY1"),
                     ("22", "KEY2"), ("23", "KEY_TALK"), ("24", "I2C_SDA"), ("25", "I2C_SCL")):
        a = P("U1", pin); w(net, a, (a[0], a[1] + 2)); lab(net, (a[0], a[1] + 2), "D")
    # PDM 麦克风（IO38 供电，IO39 时钟，IO40 数据）
    titles.append(("PDM 麦克风（IO38 供电）", (86, 113)))
    place("MK1", 100, 140, 180); FOVR["MK1"] = [(100, 132.6, None), (113, 151.0, "left")]
    w("MIC_DATA", ("U1", "33"), (85, 135), (85, 136), ("MK1", "3"))
    w("MIC_CLK", ("U1", "32"), (87, 137), (87, 142), ("MK1", "4"))
    w("MIC_PWR", ("U1", "31"), (83, 139), (83, 148), (112, 148), (112, 144), ("MK1", "1"))
    w(G, ("MK1", "2"), (110, 136), (110, 141), ("MK1", "6")); w(G, ("MK1", "5"), (110, 138)); pwr(G, (110, 138), "R")
    place("C22", 100, 151); pwr(G, ("C22", "2"))
    # 上拉：屏 RST / CS
    for ref, x, net in (("R13", 142, "EPD_RST"), ("R14", 152, "EPD_CS")):
        place(ref, x, 149); pwr("3V3", (ref, "1"))
        a = P(ref, "2"); w(net, a, (a[0], a[1] + 2)); lab(net, (a[0], a[1] + 2), "D")

    # ---------- 功放 + 喇叭 ----------
    titles.append(("I2S 功放 MAX98357A + 8Ω 1W 喇叭（SD 低=关断）", (120, 104)))
    place("U5", 150, 125); FOVR["U5"] = [(150, 107.4, None), (150, 141.0, None)]
    a = P("U5", "1"); w("I2S_DIN", a, (a[0] - 4, a[1])); lab("I2S_DIN", (a[0] - 4, a[1]), "L")
    w(G, ("U5", "3"), (135, 121)); pwr(G, (135, 121), "L")
    w("AMP_SD", ("U5", "4"), (124, 123)); lab("AMP_SD", (124, 123), "L")
    place("R20", 130, 126); pwr(G, ("R20", "2"))
    w("VBAT", ("U5", "7"), (134, 129), (134, 131), ("U5", "8")); w("VBAT", (134, 131), (134, 136), (114, 136)); pwr("VBAT", (114, 136))
    place("C23", 128, 139); place("C24", 120, 139); pwr(G, ("C23", "2")); pwr(G, ("C24", "2"))
    pwr(G, ("U5", "17"))
    a = P("U5", "16"); w("I2S_BCLK", a, (a[0] + 4, a[1])); lab("I2S_BCLK", (a[0] + 4, a[1]), "R")
    a = P("U5", "14"); w("I2S_LRCLK", a, (a[0] + 4, a[1])); lab("I2S_LRCLK", (a[0] + 4, a[1]), "R")
    w(G, ("U5", "15"), (165, 119)); pwr(G, (165, 119), "R")
    w(G, ("U5", "11"), (165, 127)); pwr(G, (165, 127), "R")
    place("LS1", 174, 131, 0, mirror="x"); FOVR["LS1"] = [(176, 127.5, "left"), (176, 134.5, "left")]
    w("SPK_P", ("U5", "9"), ("LS1", "1")); w("SPK_N", ("U5", "10"), ("LS1", "2"))

    # ---------- 墨水屏 ----------
    titles.append(("墨水屏 GDEY042T81 接口与升压（按规格书第 31 页参考电路）", (186, 72)))
    place("J2", 260, 130)
    # 升压：L1 / Q1 / D3 / C14 / D1 / D2
    place("Q1", 216, 104, 0, mirror=True); place("L1", 206, 95); place("D3", 230, 95, 180)
    place("C12", 190, 98); place("C14", 218, 87, 180); place("D1", 206, 80, 180); place("D2", 230, 80, 180)
    place("R15", 234, 104, 90); place("R16", 214, 114)
    FOVR["Q1"] = [(210, 103, "right"), (210, 105, "right")]
    w("3V3", (190, 95), ("L1", "1")); pwr("3V3", (190, 95)); pwr(G, ("C12", "2"))
    w("EPD_SW", ("L1", "2"), ("D3", "2")); w("EPD_SW", ("Q1", "3"), (214, 95)); w("EPD_SW", ("C14", "1"), (218, 95))
    w("PREVGH", ("D3", "1"), (244, 95)); lab("PREVGH", (244, 95), "R")
    w("EPD_NEG", ("C14", "2"), (218, 80)); w("EPD_NEG", ("D1", "1"), ("D2", "2"))
    w(G, ("D2", "1"), (237, 80)); pwr(G, (237, 80))
    w("PREVGL", ("D1", "2"), (198, 80)); lab("PREVGL", (198, 80), "L")
    w("EPD_GDR", ("J2", "2"), (228, 109), (228, 104), ("Q1", "1")); w("EPD_GDR", (228, 104), ("R15", "1")); w(G, ("R15", "2"), (239, 104)); pwr(G, (239, 104))
    w("EPD_RESE", ("J2", "3"), (214, 111), ("Q1", "2")); pwr(G, ("R16", "2"))
    place("C15", 247, 115, 270); w("EPD_VSH2", ("J2", "5"), ("C15", "1")); w(G, ("C15", "2"), (242, 115)); pwr(G, (242, 115), "L")
    w(G, ("J2", "8"), (252, 121)); pwr(G, (252, 121), "L")
    for pin, net in (("9", "EPD_BUSY"), ("10", "EPD_RST"), ("11", "EPD_DC"), ("12", "EPD_CS"), ("13", "EPD_SCK"), ("14", "EPD_MOSI")):
        a = P("J2", pin); w(net, a, (244, a[1])); lab(net, (244, a[1]), "L")
    # 下排去耦电容（阶梯走线，互不交叉）
    w("3V3", ("J2", "15"), (254, 135), (254, 137))
    stair = [("24", "EPD_VCOM", "C21", 250), ("23", "PREVGL", "C20", 242), ("22", "EPD_VSL", "C19", 234),
             ("21", "PREVGH", "C13", 226), ("20", "EPD_VSH1", "C18", 218), ("18", "EPD_VDD", "C17", 210),
             ("17", G, None, 205), ("16", "3V3", "C16", 196)]
    for pin, net, cref, x in stair:
        a = P("J2", pin)
        if cref:
            place(cref, x, 165)
            w(net, a, (x, a[1]), (cref, "1")); pwr(G, (cref, "2"))
        else:
            w(net, a, (x, a[1]), (x, 162)); pwr(G, (x, 162))
    lab("PREVGL", (253, P("J2", "23")[1]), "L"); lab("PREVGH", (253, P("J2", "21")[1]), "L")
    w("3V3", (196, 137), (192, 137)); pwr("3V3", (192, 137))

    # ---------- 温湿度 + 按键 ----------
    titles.append(("温湿度 SHT40（I2C 0x44）", (8, 186)))
    place("U2", 50, 200)
    place("R9", 38, 196); place("R8", 33, 209); place("C11", 64, 204)
    w("I2C_SDA", ("U2", "1"), (26, 199)); lab("I2C_SDA", (26, 199), "L"); pwr("3V3", ("R9", "1"))
    w("I2C_SCL", ("U2", "2"), (41, 201), (41, 212), (26, 212)); lab("I2C_SCL", (26, 212), "L"); pwr("3V3", ("R8", "1"))
    w(G, ("U2", "4"), (59, 199)); pwr(G, (59, 199), "R")
    w("3V3", ("U2", "3"), (68, 201)); pwr("3V3", (68, 201)); pwr(G, ("C11", "2"))
    w(G, ("U2", "5"), (59, 203)); pwr(G, (59, 203))
    titles.append(("按键：设置 / 切换 / 说话（IO4/5/6，深睡可唤醒）", (78, 186)))
    for sw, r, x, net in (("SW1", "R10", 100, "KEY1"), ("SW2", "R11", 140, "KEY2"), ("SW3", "R19", 180, "KEY_TALK")):
        place(sw, x, 205); place(r, x - 12, 201)
        w(net, (sw, "1"), (x - 18, 204)); lab(net, (x - 18, 204), "L")
        pwr("3V3", (r, "1")); pwr(G, (sw, "4"))

    # ---------- 下载/救砖接口 + 测试点 ----------
    titles.append(("下载接口 J3 与测试点", (96, 166)))
    notes.append(("程序走 Type-C（原生 USB）。救砖：J3 的 B(IO0) 接 G，E 碰一下 G 复位 → 进下载模式", (96, 170)))
    place("J3", 118, 180); FOVR["J3"] = [(119, 176.4, None), (119, 189.0, None)]
    w(G, ("J3", "1"), (113, 178)); pwr(G, (113, 178), "L")
    w("BOOT", ("J3", "2"), (102, 180)); lab("BOOT", (102, 180), "L")
    place("R12", 107, 177); pwr("3V3", ("R12", "1"))
    w("EN", ("J3", "3"), (106, 182)); lab("EN", (106, 182), "L")
    for i, net in enumerate(["3V3", "VBAT", "TXD0", "RXD0"]):
        ref = f"TP{i + 1}"; x = 136 + 13 * i
        place(ref, x, 180)
        a = P(ref, "1")
        if net in ("3V3", "VBAT"):
            w(net, a, (a[0], a[1] + 3), (a[0] - 3, a[1] + 3)); pwr(net, (a[0] - 3, a[1] + 3))
        else:
            w(net, a, (a[0], a[1] + 3), (a[0] + 2, a[1] + 3)); lab(net, (a[0] + 2, a[1] + 3), "R")


# ================= 连接性检查 / 分段 / 结点 =================
def finalize():
    pin_at = {}   # pt -> [(ref, pin, net)]
    for ref in placed:
        p = PARTS[ref]
        for n in lib_h(lib_symbol(*p["sym"])):
            pin_at.setdefault(P(ref, n), []).append((ref, n, p["pins"].get(n)))
    pow_at = {}
    for net, pt, d in powers + [(n, pt, "U") for n, pt in flags]:
        pow_at.setdefault(pt, []).append(net)
    lab_at = {}
    for net, pt, d in labels:
        lab_at.setdefault(pt, []).append(net)
    poi = set(pin_at) | set(pow_at) | set(lab_at) | {s[0] for s in segs} | {s[1] for s in segs}
    # 在线段中间落点处打断
    out = []
    for a, b, net in segs:
        cut = [a, b]
        for q in poi:
            if a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1]):
                cut.append(q)
            elif a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0]):
                cut.append(q)
        cut = sorted(set(cut))
        out += [(c, d, net) for c, d in zip(cut, cut[1:])]
    # 线段中间穿过别的线段端点已处理；检查连通
    par = {}
    def f(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for a, b, _ in out:
        par[f(a)] = f(b)
    comp = {}
    def add(pt, net, what):
        comp.setdefault(f(pt), []).append((net, what))
    for a, b, net in out:
        add(a, net, "wire")
    for pt, lst in pin_at.items():
        for ref, n, net in lst:
            add(pt, net, f"{ref}.{n}")
    for pt, lst in pow_at.items():
        for net in lst: add(pt, net, "power")
    for pt, lst in lab_at.items():
        for net in lst: add(pt, net, "label")
    bad = 0
    for k, items in comp.items():
        nets = {n for n, _ in items}
        if len(nets) > 1 and len(items) > 1:
            print("!! 短路/错连", nets, items[:8]); bad += 1
    # 未接的引脚 → 自动挂标签 / 不连接
    touched = set(pow_at) | set(lab_at) | {s[0] for s in out} | {s[1] for s in out}
    auto, nc = [], []
    for pt, lst in pin_at.items():
        for ref, n, net in lst:
            if pt in touched or (len(lst) > 1 and net):
                continue
            if net is None:
                nc.append(pt)
            else:
                auto.append((ref, n, net, pt))
    # 结点：导线端点 + 引脚 + 电源脚 ≥ 3
    cnt = {}
    for a, b, _ in out:
        cnt[a] = cnt.get(a, 0) + 1; cnt[b] = cnt.get(b, 0) + 1
    for pt in cnt:
        cnt[pt] += len(pin_at.get(pt, [])) + len(pow_at.get(pt, []))
    junc = [pt for pt, c in cnt.items() if c >= 3]
    return out, junc, auto, nc, bad


# ================= 输出 =================
def mm(v): return round(v * H, 4)


def field_xy(ref, sym):
    """按旋转后外框决定位号/值的位置（单位 h）。返回 [(x,y,just), (x,y,just)]。"""
    q = placed[ref]
    bx0, bx1, by0, by1 = bbox(sym)
    cs = [xf(x / H, y / H, q["rot"], q["mirror"]) for x in (bx0, bx1) for y in (by0, by1)]
    X0 = q["x"] + min(c[0] for c in cs); X1 = q["x"] + max(c[0] for c in cs)
    Y0 = q["y"] - max(c[1] for c in cs); Y1 = q["y"] - min(c[1] for c in cs)
    if ref in FOVR:
        return FOVR[ref]
    pins = lib_h(sym)
    two = len(pins) == 2 and not ref.startswith("BT")
    if ref.startswith("TP"):
        return [(X1 + 1, Y0 + 0.5, "left"), (X1 + 1, Y0 + 2, "left")]
    if two:
        vertical = (Y1 - Y0) > (X1 - X0)
        if vertical:
            return [(X1 + 0.8, q["y"] - 0.6, "left"), (X1 + 0.8, q["y"] + 1.0, "left")]
        return [((X0 + X1) / 2, min(Y0, q["y"] - 1.5) - 0.8, None), ((X0 + X1) / 2, max(Y1, q["y"] + 1.5) + 1.6, None)]
    return [((X0 + X1) / 2, Y0 - 1.0, None), ((X0 + X1) / 2, Y1 + 1.8, None)]


def main():
    global PARTS
    PARTS = {p["ref"]: p for p in D.PARTS}
    layout()
    miss = [r for r in PARTS if r not in placed]
    assert not miss, f"未摆放: {miss}"
    out, junc, auto, nc, bad = finalize()
    used = {}
    items = []
    root = U()
    pidx = [0]

    def inst(key, sym, ref, value, x, y, rot, mirror, fields, in_bom=True, on_board=True, extra_props=()):
        used[key] = sym
        ptxt = []
        fa = 90 if rot in (90, 270) else 0      # 字段角度相对符号，竖放符号要转回来
        for k, v, fx, fy, just, hide in fields:
            if just and ((rot in (180, 270)) != (bool(mirror) and mirror != "x")):   # 旋转 180/270 或镜像后 KiCad 会把对齐方向翻过来
                just = {"left": "right", "right": "left"}[just]
            j = f" (justify {just})" if just else ""
            h = " (hide yes)" if hide else ""
            ptxt.append(f'\t\t(property "{k}" "{v}" (at {mm(fx)} {mm(fy)} {fa}) (effects (font (size 1.27 1.27)){j}{h}))')
        pins = "".join(f'\n\t\t(pin "{n}" (uuid "{U()}"))' for n in pins_of(sym))
        mir = " (mirror x)" if mirror == "x" else " (mirror y)" if mirror else ""
        items.append(f'\t(symbol (lib_id "{key}") (at {mm(x)} {mm(y)} {rot}){mir} (unit 1) (exclude_from_sim no) '
                     f'(in_bom {"yes" if in_bom else "no"}) (on_board {"yes" if on_board else "no"}) (dnp no) (uuid "{U()}")\n'
                     + "\n".join(ptxt) + pins +
                     f'\n\t\t(instances (project "thermo_clock" (path "/{root}" (reference "{ref}") (unit 1)))))')

    for ref, q in placed.items():
        p = PARTS[ref]
        sym = lib_symbol(*p["sym"])
        key = f'{p["sym"][0]}:{p["sym"][1]}'
        (rx, ry, rj), (vx, vy, vj) = field_xy(ref, sym)
        fp = f'{p["fp"][0]}:{p["fp"][1]}' if p["fp"] else ""
        fields = [("Reference", ref, rx, ry, rj, False), ("Value", p["value"], vx, vy, vj, False),
                  ("Footprint", fp, q["x"], q["y"], None, True), ("Datasheet", "", q["x"], q["y"], None, True),
                  ("LCSC", p.get("lcsc", ""), q["x"], q["y"], None, True)]
        inst(key, sym, ref, p["value"], q["x"], q["y"], q["rot"], q["mirror"], fields,
             in_bom=not ref.startswith(("TP", "BT")), on_board=True)

    PSYM = {"GND": "GND", "3V3": "+3V3", "VBAT": "+BATT", "VBUS": "VBUS"}
    for net, (x, y), d in powers:
        pidx[0] += 1
        sym = lib_symbol("power", PSYM[net]); key = f"power:{PSYM[net]}"
        if net == "GND":
            rot = {"D": 0, "R": 90, "U": 180, "L": 270}[d]
            vpos = (x, y + 3.2, None, d != "D")
        else:
            rot = {"U": 0, "L": 90, "D": 180, "R": 270}[d]
            vpos = (x, y - 3.0, None, d != "U")
        fields = [("Reference", f"#PWR{pidx[0]:03d}", x, y, None, True), ("Value", net, vpos[0], vpos[1], None, vpos[3])]
        inst(key, sym, f"#PWR{pidx[0]:03d}", net, x, y, rot, False, fields, in_bom=False, on_board=False)
    for i, (net, (x, y)) in enumerate(flags):
        sym = lib_symbol("power", "PWR_FLAG")
        fields = [("Reference", f"#FLG{i + 1}", x, y, None, True), ("Value", "PWR_FLAG", x, y - 3, None, True)]
        inst("power:PWR_FLAG", sym, f"#FLG{i + 1}", "PWR_FLAG", x, y, 0, False, fields, in_bom=False, on_board=False)

    for a, b, _ in out:
        items.append(f'\t(wire (pts (xy {mm(a[0])} {mm(a[1])}) (xy {mm(b[0])} {mm(b[1])})) (stroke (width 0) (type default)) (uuid "{U()}"))')
    for x, y in junc:
        items.append(f'\t(junction (at {mm(x)} {mm(y)}) (diameter 0) (color 0 0 0 0) (uuid "{U()}"))')
    LD = {"L": (180, "right bottom"), "R": (0, "left bottom"), "U": (90, "left bottom"), "D": (270, "right bottom")}
    for net, (x, y), d in labels:
        ang, just = LD[d]
        items.append(f'\t(label "{net}" (at {mm(x)} {mm(y)} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{U()}"))')
    for ref, n, net, (x, y) in auto:
        print("  自动标签", ref, n, net)
        lx, ly, a = lib_h(lib_symbol(*PARTS[ref]["sym"]))[n]
        q = placed[ref]
        a = (a + q["rot"]) % 360 if not q["mirror"] else (180 - a + q["rot"]) % 360
        ang = (a + 180) % 360
        just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
        items.append(f'\t(label "{net}" (at {mm(x)} {mm(y)} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{U()}"))')
    for x, y in nc:
        items.append(f'\t(no_connect (at {mm(x)} {mm(y)}) (uuid "{U()}"))')
    for t, (x, y) in titles:
        items.append(f'\t(text "{t}" (exclude_from_sim no) (at {mm(x)} {mm(y)} 0) (effects (font (size 2 2) (thickness 0.3) bold) (justify left bottom)) (uuid "{U()}"))')
    for t, (x, y) in notes:
        items.append(f'\t(text "{t}" (exclude_from_sim no) (at {mm(x)} {mm(y)} 0) (effects (font (size 1.5 1.5)) (justify left bottom)) (uuid "{U()}"))')

    libtxt = []
    for key, sym in used.items():
        s2 = list(sym); s2[1] = f'"{key}"'
        libtxt.append("\t\t" + dump(s2, 2))
    txt = f'''(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")
\t(uuid "{root}")
\t(paper "{PAPER}")
\t(title_block (title "知时 温湿度时钟 主板") (date "2026-11-21") (rev "V1.0") (company "") (comment 1 "ESP32-C3 + GDEY042T81 4.2寸墨水屏 + SHT40 + 603562 锂电") (comment 2 "由 hw/design.py + gen_sch.py 自动生成，改电路请改 design.py"))
\t(lib_symbols
{chr(10).join(libtxt)}
\t)
{chr(10).join(items)}
\t(sheet_instances (path "/" (page "1")))
)
'''
    open(OUT, "w", encoding="utf-8").write(txt)
    print("written", OUT, "| 导线", len(out), "结点", len(junc), "自动标签", len(auto), "不连接", len(nc), "| 错连", bad)


if __name__ == "__main__":
    main()
