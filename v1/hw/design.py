# -*- coding: utf-8 -*-
"""知时温湿度时钟 —— 电路的唯一数据源（网表 + 器件 + 板上位置）。
gen_sch.py 用它生成 KiCad 原理图，gen_pcb.py 用它生成 PCB。改电路只改这里。

坐标约定（PCB）：从【背面】看（元件全贴在 F.Cu，F 面朝后壳），原点在 PCB 左上角，单位 mm，y 向下。
PCB 88 x 74，对应外壳外形 95 x 83（前视）。外壳前视坐标 X_front = 95 - (px + 3.5)，Y = py + 5.0。
"""

# ---------- 库 ----------
KI = "C:/Users/myl/AppData/Local/Programs/KiCad/10.0/share/kicad"
LCSC_SYM = "lib/lcsc.kicad_sym"
LCSC_FP = "lib/lcsc.pretty"
LOCAL_FP = "lib/thermo.pretty"

R0402 = ("Resistor_SMD", "R_0402_1005Metric")
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
C0402 = ("Capacitor_SMD", "C_0402_1005Metric")
C0603 = ("Capacitor_SMD", "C_0603_1608Metric")
C0805 = ("Capacitor_SMD", "C_0805_2012Metric")

# 无源件：值 -> (封装, LCSC)
RES = {"5.1k": (R0402, "C25905"), "3.3k": (R0402, "C25890"), "1k": (R0402, "C11702"),
       "10k": (R0402, "C25744"), "100k": (R0402, "C25741"), "1M": (R0402, "C26083"),
       "2.2R": (R0603, "C22939")}
CAP = {"100nF": (C0402, "C1525"), "18pF": (C0402, "C1549"), "1uF": (C0603, "C15849"),
       "10uF": (C0603, "C19702"), "4.7uF/25V": (C0805, "C1779"), "22uF": (C0805, "C45783")}

PARTS = []   # dict: ref, kind, value, sym(lib,name), fp(lib,name), lcsc, pins{pin:net}, pos(px,py,rot), dnp


def part(ref, value, sym, fp, lcsc, pins, pos, note=""):
    PARTS.append(dict(ref=ref, value=value, sym=sym, fp=fp, lcsc=lcsc, pins=pins, pos=pos, note=note))


def R(ref, val, a, b, pos):
    fp, lcsc = RES[val]
    part(ref, val.replace("R", "Ω") if val.endswith("R") else val, ("Device", "R"), fp, lcsc, {"1": a, "2": b}, pos)


def C(ref, val, a, b, pos):
    fp, lcsc = CAP[val]
    part(ref, val, ("Device", "C"), fp, lcsc, {"1": a, "2": b}, pos)


GND = "GND"

# ================= USB / 充电 =================
part("J1", "TYPE-C 16P", ("lcsc", "TYPE-C16PIN2MD"), ("lcsc", "USB-C-SMD_TYPE-C-16PIN-2MD-073"), "C2765186",
     {"A4B9": "VBUS", "B4A9": "VBUS", "A1B12": GND, "B1A12": GND, "13": GND, "14": GND,
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN",
      "A8": None, "B8": None}, (84.5, 58.0, 90))
R("R1", "5.1k", "CC1", GND, (80.0, 55.0, 90))
R("R2", "5.1k", "CC2", GND, (80.0, 61.0, 90))
C("C1", "10uF", "VBUS", GND, (82.5, 51.0, 0))
part("U4", "TP4054", ("lcsc", "TP4054"), ("lcsc", "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL"), "C32574",
     {"4": "VBUS", "2": GND, "3": "VBAT", "5": "PROG", "1": "CHRG"}, (77.0, 51.0, 0))
R("R3", "3.3k", "PROG", GND, (73.5, 52.5, 90))
R("R4", "1k", "VBUS", "LED_A", (84.5, 47.0, 0))
part("LED1", "红 充电", ("Device", "LED"), ("LED_SMD", "LED_0603_1608Metric"), "C2286",
     {"1": "CHRG", "2": "LED_A"}, (87.0, 47.0, 90))
C("C2", "4.7uF/25V", "VBAT", GND, (73.0, 47.5, 90))
part("BT1", "电池 603562", ("Connector_Generic", "Conn_01x02"), ("thermo", "BAT_PADS"), "",
     {"1": "VBAT", "2": GND}, (67.5, 30.0, 0), note="锂电池引线焊盘，不贴片")

# ================= 电源 3V3 =================
part("U3", "RT9080-33", ("lcsc", "RT9080-33GJ5"), ("lcsc", "TSOT-23-5_L2.9-W1.6-P0.95-LS2.8-BL"), "C841192",
     {"1": "VBAT", "3": "VBAT", "2": GND, "5": "3V3", "4": None}, (34.0, 62.0, 0))
C("C3", "1uF", "VBAT", GND, (34.0, 58.5, 0))
C("C4", "22uF", "3V3", GND, (38.0, 62.0, 90))
C("C5", "10uF", "3V3", GND, (29.0, 66.5, 90))
C("C6", "100nF", "3V3", GND, (29.0, 69.0, 0))
# 电池电压采样（1M/1M，约 2µA）
R("R5", "1M", "VBAT", "VBAT_ADC", (12.0, 52.0, 90))
R("R6", "1M", "VBAT_ADC", GND, (14.0, 52.0, 90))
C("C7", "100nF", "VBAT_ADC", GND, (16.0, 52.0, 90))

# ================= ESP32-C3 =================
U1 = {"3": "3V3", "8": "EN", "12": "XTAL32_P", "13": "XTAL32_N", "5": "I2C_SCL", "6": "KEY1",
      "18": "VBAT_ADC", "19": "KEY2", "20": "EPD_SCK", "21": "EPD_MOSI", "22": "I2C_SDA", "23": "EPD_DC",
      "16": "EPD_CS", "26": "USB_DN", "27": "USB_DP", "30": "EPD_BUSY", "31": "EPD_RST"}
for p in ["1", "2", "11", "14"] + [str(i) for i in range(36, 54)]:
    U1[p] = GND
for p in ["4", "7", "9", "10", "15", "17", "24", "25", "28", "29", "32", "33", "34", "35"]:
    U1[p] = None
part("U1", "ESP32-C3-MINI-1-H4X", ("lcsc", "ESP32-C3-MINI-1-H4X"), ("lcsc", "WIFIM-SMD_ESP32-C3-MINI-1"),
     "C41349510", U1, (20.0, 63.0, 180))
R("R7", "10k", "3V3", "EN", (30.0, 55.0, 0))
C("C8", "1uF", "EN", GND, (30.0, 57.5, 0))
part("Y1", "32.768kHz", ("lcsc", "Q13FC1350000400"), ("lcsc", "FC-135R_L3.2-W1.5"), "C32346",
     {"1": "XTAL32_P", "2": "XTAL32_N"}, (22.5, 52.0, 0))
C("C9", "18pF", "XTAL32_P", GND, (20.0, 49.5, 90))
C("C10", "18pF", "XTAL32_N", GND, (25.0, 49.5, 90))
R("R8", "10k", "3V3", "I2C_SCL", (8.0, 60.0, 90))
R("R9", "10k", "3V3", "I2C_SDA", (10.0, 60.0, 90))
R("R10", "100k", "3V3", "KEY1", (68.0, 6.5, 90))
R("R11", "100k", "3V3", "KEY2", (78.0, 6.5, 90))
R("R12", "10k", "3V3", "EPD_DC", (40.0, 66.0, 90))
R("R13", "100k", "3V3", "EPD_RST", (42.0, 66.0, 90))
R("R14", "100k", "3V3", "EPD_CS", (44.0, 66.0, 90))
part("SW1", "设置", ("lcsc", "K2-1114SA-A4SW-06"), ("lcsc", "KEY-SMD_4P-L4.8-W4.6-P1.70-LS6.2"), "C136662",
     {"1": "KEY1", "4": GND, "2": None, "3": None}, (72.0, 2.3, 180))
part("SW2", "切换", ("lcsc", "K2-1114SA-A4SW-06"), ("lcsc", "KEY-SMD_4P-L4.8-W4.6-P1.70-LS6.2"), "C136662",
     {"1": "KEY2", "4": GND, "2": None, "3": None}, (82.0, 2.3, 180))

# ================= 温湿度 =================
part("U2", "SHT40-AD1B", ("lcsc", "SHT40-AD1B-R3"), ("lcsc", "DFN-4_L1.5-W1.5-P0.8-TL-EP"), "C2848306",
     {"1": "I2C_SDA", "2": "I2C_SCL", "3": "3V3", "4": GND, "5": GND}, (2.6, 60.0, 90))
C("C11", "100nF", "3V3", GND, (2.6, 63.2, 0))

# ================= 墨水屏（按 GDEY042T81 规格书第 31 页参考电路） =================
part("Q1", "AO3400A", ("lcsc", "AO3400A"), ("lcsc", "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR"), "C20917",
     {"1": "EPD_GDR", "2": "EPD_RESE", "3": "EPD_SW"}, (52.0, 63.0, 0))
R("R15", "1M", "EPD_GDR", GND, (49.0, 63.0, 90))
R("R16", "2.2R", "EPD_RESE", GND, (52.0, 67.0, 0))
part("L1", "47uH 500mA", ("lcsc", "AWL3225FP470MTF"), ("lcsc", "IND-SMD_L3.2-W2.5-1"), "C2846230",
     {"1": "3V3", "2": "EPD_SW"}, (52.0, 57.5, 0))
C("C12", "4.7uF/25V", "3V3", GND, (47.5, 57.5, 90))
part("D3", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "EPD_SW", "1": "PREVGH"}, (57.5, 55.0, 90))
C("C13", "1uF", "PREVGH", GND, (59.5, 60.0, 90))
C("C14", "4.7uF/25V", "EPD_SW", "EPD_NEG", (47.5, 52.5, 0))
part("D2", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "EPD_NEG", "1": GND}, (52.0, 50.5, 0))
part("D1", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "PREVGL", "1": "EPD_NEG"}, (52.0, 47.5, 180))

FPC = {"1": None, "2": "EPD_GDR", "3": "EPD_RESE", "4": None, "5": "EPD_VSH2", "6": None, "7": None,
       "8": GND, "9": "EPD_BUSY", "10": "EPD_RST", "11": "EPD_DC", "12": "EPD_CS", "13": "EPD_SCK",
       "14": "EPD_MOSI", "15": "3V3", "16": "3V3", "17": GND, "18": "EPD_VDD", "19": None,
       "20": "EPD_VSH1", "21": "PREVGH", "22": "EPD_VSL", "23": "PREVGL", "24": "EPD_VCOM"}
part("J2", "FPC 24P 0.5 双面接", ("lcsc", "FPC-05FB-24PH20"), ("lcsc", "FPC-SMD_24P-P0.50_FPC-05FB-24PH20"), "C2856831",
     FPC, (66.5, 68.0, 0), note="上下双面触点：屏 FPC 触点朝哪面都能接通（照片核实触点朝屏正面）")
# 去耦电容按排线座引脚顺序排（左 24 脚 VCOM → 右 15/16 脚 3V3），各自对准引脚扇出，互不交叉；
# J2 第 n 脚 x = 66.5 + 5.75 - 0.5(n-1)。VSH2（5 脚）单独放在 5 脚正上方。
for ref, net, x in [("C21", "EPD_VCOM", 55.0), ("C20", "PREVGL", 56.5), ("C19", "EPD_VSL", 58.0),
                    ("C18", "EPD_VSH1", 61.0), ("C17", "EPD_VDD", 62.5), ("C16", "3V3", 64.0), ("C15", "EPD_VSH2", 70.25)]:
    C(ref, "1uF", net, GND, (x, 60.0, 90))

# ================= 测试点（烧录救砖 / 调试） =================
# 下载/救砖接口 J3：1x3 2.54 金属化孔（G / BOOT=IO9 / EN），不贴件；后盖翻板凹槽里开孔 + 导向套，
# 装着壳子也能把排针压进去。程序数据走 Type-C（ESP32-C3 原生 USB），这 3 脚只负责强制进下载模式。
part("J3", "PROG G/BOOT/EN", ("Connector_Generic", "Conn_01x03"), ("thermo", "PROG_1x03_LOCK"), "",
     {"1": GND, "2": "EPD_DC", "3": "EN"}, (35.0, 42.0, 0), note="不贴件，排针压接")
for i, (net, x, y) in enumerate([("3V3", 41, 42), ("VBAT", 44, 42), ("EPD_RST", 47, 42), ("EPD_BUSY", 50, 42)]):
    part(f"TP{i + 1}", {"EPD_DC": "BOOT/IO9", "EPD_RST": "TXD0", "EPD_BUSY": "RXD0"}.get(net, net),
         ("Connector", "TestPoint"), ("TestPoint", "TestPoint_Pad_D1.0mm"), "", {"1": net}, (x, y, 0))

PWR_NETS = ["VBUS", "VBAT", "3V3", GND]


def nets():
    out = {}
    for p in PARTS:
        for pin, n in p["pins"].items():
            if n:
                out.setdefault(n, []).append((p["ref"], pin))
    return out


if __name__ == "__main__":
    n = nets()
    for k in sorted(n):
        print(f"{k:12} {len(n[k]):3}  " + " ".join(f"{r}.{p}" for r, p in n[k][:12]))
    single = [k for k, v in n.items() if len(v) < 2]
    print("单端网络:", single)
    print("器件数", len(PARTS))
