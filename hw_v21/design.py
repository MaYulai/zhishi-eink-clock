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
     {"1": "VBAT", "2": GND}, (59.0, 39.5, 0), note="锂电池引线焊盘，不贴片")

# ================= 电源 3V3 =================
part("U3", "RT9080-33", ("lcsc", "RT9080-33GJ5"), ("lcsc", "TSOT-23-5_L2.9-W1.6-P0.95-LS2.8-BL"), "C841192",
     {"1": "VBAT", "3": "VBAT", "2": GND, "5": "3V3", "4": None}, (14.0, 41.0, 0))
C("C3", "1uF", "VBAT", GND, (10.0, 41.0, 90))
C("C4", "22uF", "3V3", GND, (18.5, 41.0, 90))
C("C5", "10uF", "3V3", GND, (21.0, 45.0, 0))
C("C6", "100nF", "3V3", GND, (24.5, 45.0, 0))
# 电池电压采样（1M/1M，约 2µA）
R("R5", "1M", "VBAT", "VBAT_ADC", (15.0, 52.0, 90))
R("R6", "1M", "VBAT_ADC", GND, (17.0, 52.0, 90))
C("C7", "100nF", "VBAT_ADC", GND, (19.0, 52.0, 90))
# USB 插入检测（VBUS/2 → IO2，插电时进入“唤醒词”模式；深睡 ext0 高电平唤醒）
R("R17", "100k", "VBUS", "VBUS_DET", (15.0, 56.0, 90))
R("R18", "100k", "VBUS_DET", GND, (17.0, 56.0, 90))

# ================= ESP32-S3-WROOM-1-N16R8 =================
# 旋转 180° 放置，天线朝板底边（+y）。IO35/36/37 被八线 PSRAM 占用，IO3/45/46 为启动配置脚，均不接。
# 引脚分配按走线方向排（双层板能布通的关键）：
#   右列（朝 J2/J1）：12 IO8=BUSY, 11 IO18=RST, 10 IO17=DC, 7 IO7=CS, 6 IO6=SCK, 5 IO5=MOSI —— 自上而下与 J2 引脚顺序一致，嵌套不交叉
#   上排（朝电池区/顶部按键/功放）：17 IO9=AMP_SD, 18 IO10=BCLK, 19 IO11=LRCLK, 20 IO12=DIN,
#                                  21 IO13=KEY1, 22 IO14=KEY2, 23 IO21=KEY_TALK（RTC 脚，深睡 ext1 唤醒）, 24/25 IO47/48=I2C
U1 = {"2": "3V3", "3": "EN",
      "5": "EPD_MOSI", "6": "EPD_SCK", "7": "EPD_CS",
      "8": "XTAL32_P", "9": "XTAL32_N", "10": "EPD_DC", "11": "EPD_RST", "12": "EPD_BUSY",
      "13": "USB_DN", "14": "USB_DP",
      "17": "AMP_SD", "18": "I2S_BCLK", "19": "I2S_LRCLK", "20": "I2S_DIN",
      "21": "KEY1", "22": "KEY2", "23": "KEY_TALK",
      "24": "I2C_SDA", "25": "I2C_SCL",
      "27": "BOOT", "31": "MIC_PWR", "32": "MIC_CLK", "33": "MIC_DATA",
      "36": "RXD0", "37": "TXD0", "38": "VBUS_DET", "39": "VBAT_ADC",
      "1": GND, "40": GND, "41": GND}
for p in ["4", "15", "16", "26", "28", "29", "30", "34", "35"]:
    U1[p] = None
part("U1", "ESP32-S3-WROOM-1-N16R8", ("lcsc", "ESP32-S3-WROOM-1"), ("lcsc", "WIRELM-SMD_ESP32-S3-WROOM-1"),
     "C2913202", U1, (31.0, 57.6, 180))
R("R7", "10k", "3V3", "EN", (43.0, 66.0, 90))
C("C8", "1uF", "EN", GND, (43.0, 68.5, 0))
R("R12", "10k", "3V3", "BOOT", (24.0, 47.0, 0))
part("Y1", "32.768kHz", ("lcsc", "Q13FC1350000400"), ("lcsc", "FC-135R_L3.2-W1.5"), "C32346",
     {"1": "XTAL32_P", "2": "XTAL32_N"}, (43.5, 56.5, 90))
C("C9", "18pF", "XTAL32_P", GND, (45.5, 59.0, 0))
C("C10", "18pF", "XTAL32_N", GND, (45.5, 54.0, 0))
R("R8", "10k", "3V3", "I2C_SCL", (8.0, 60.0, 90))
R("R9", "10k", "3V3", "I2C_SDA", (10.0, 60.0, 90))
R("R13", "100k", "3V3", "EPD_RST", (44.5, 71.0, 90))
R("R14", "100k", "3V3", "EPD_CS", (46.5, 71.0, 90))

# ================= 按键（顶边三键：设置 / 切换 / 说话；深睡 ext1 任一按下唤醒） =================
for sw, r, x, net, name in [("SW1", "R10", 66.0, "KEY1", "设置"), ("SW2", "R11", 74.0, "KEY2", "切换"),
                            ("SW3", "R19", 82.0, "KEY_TALK", "说话")]:
    part(sw, name, ("lcsc", "K2-1114SA-A4SW-06"), ("lcsc", "KEY-SMD_4P-L4.8-W4.6-P1.70-LS6.2"), "C136662",
         {"1": net, "4": GND, "2": None, "3": None}, (x, 2.3, 180))
    R(r, "100k", "3V3", net, (x + 4.0, 3.0, 90))

# ================= 温湿度 =================
part("U2", "SHT40-AD1B", ("lcsc", "SHT40-AD1B-R3"), ("lcsc", "DFN-4_L1.5-W1.5-P0.8-TL-EP"), "C2848306",
     {"1": "I2C_SDA", "2": "I2C_SCL", "3": "3V3", "4": GND, "5": GND}, (2.6, 60.0, 90))
C("C11", "100nF", "3V3", GND, (2.6, 63.2, 0))

# ================= 音频：PDM 麦克风 + I2S 功放 =================
# 麦克风顶部开孔（朝后盖），靠右侧壁（前视）声孔；由 IO38 供电，不用时断电
part("MK1", "MSM261DGT003", ("lcsc", "MSM261DGT003"), ("lcsc", "MIC-SMD_6P-L4.0-W2.0_LMD4020T261-OC3"), "C48227730",
     {"1": "MIC_PWR", "2": GND, "5": GND, "6": GND, "4": "MIC_CLK", "3": "MIC_DATA"}, (2.5, 45.0, 0))
C("C22", "100nF", "MIC_PWR", GND, (2.5, 48.5, 0))
# MAX98357A：VDD 接电池，SD_MODE 由 IO7 控制（低=关断 <1µA，高=左声道），100k 下拉保证上电关断；GAIN 悬空 9dB
part("U5", "MAX98357A", ("lcsc", "MAX98357AETE+T"), ("lcsc", "TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5"), "C910544",
     {"1": "I2S_DIN", "2": None, "3": GND, "4": "AMP_SD", "5": None, "6": None, "7": "VBAT", "8": "VBAT",
      "9": "SPK_P", "10": "SPK_N", "11": GND, "12": None, "13": None, "14": "I2S_LRCLK", "15": GND,
      "16": "I2S_BCLK", "17": GND}, (70.0, 42.0, 0))
R("R20", "100k", "AMP_SD", GND, (66.0, 42.0, 90))
C("C23", "10uF", "VBAT", GND, (75.0, 41.8, 90))
C("C24", "100nF", "VBAT", GND, (75.0, 44.6, 90))
part("LS1", "喇叭 8Ω1W 3020", ("Connector_Generic", "Conn_01x02"), ("thermo", "SPK_PADS"), "",
     {"1": "SPK_P", "2": "SPK_N"}, (70.0, 38.0, 0), note="GSPK3020035PN-8R1.0W-L100（C530556），引线焊接，不贴片")

# ================= 墨水屏（按 GDEY042T81 规格书第 31 页参考电路） =================
# 升压电路整体放在排线座 J2 右侧空地（J1 下方），紧挨 J2 的 GDR/RESE 脚，不占 U1→J2/USB 总线走廊（双层能布通的关键）
part("Q1", "AO3400A", ("lcsc", "AO3400A"), ("lcsc", "SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR"), "C20917",
     {"1": "EPD_GDR", "2": "EPD_RESE", "3": "EPD_SW"}, (77.5, 64.6, 180))
R("R15", "1M", "EPD_GDR", GND, (75.3, 62.6, 0))
R("R16", "2.2R", "EPD_RESE", GND, (77.5, 67.6, 0))
part("L1", "47uH 500mA", ("lcsc", "AWL3225FP470MTF"), ("lcsc", "IND-SMD_L3.2-W2.5-1"), "C2846230",
     {"1": "3V3", "2": "EPD_SW"}, (81.6, 64.3, 0))
C("C12", "4.7uF/25V", "3V3", GND, (85.4, 64.3, 90))
part("D3", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "EPD_SW", "1": "PREVGH"}, (81.4, 67.3, 0))
C("C13", "1uF", "PREVGH", GND, (59.5, 60.0, 90))
C("C14", "4.7uF/25V", "EPD_SW", "EPD_NEG", (85.4, 68.6, 90))
part("D2", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "EPD_NEG", "1": GND}, (81.4, 69.9, 0))
part("D1", "MBR0530", ("lcsc", "MBR0530_C475718"), ("lcsc", "SOD-123_L2.7-W1.6-LS3.7-RD-1"), "C475718",
     {"2": "PREVGL", "1": "EPD_NEG"}, (81.4, 72.3, 180))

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
# 下载/救砖接口 J3：1x3 2.54 金属化孔（G / BOOT=IO0 / EN），不贴件；后盖翻板凹槽里开孔 + 导向套，
# 装着壳子也能把排针压进去。程序数据走 Type-C（ESP32-S3 原生 USB），这 3 脚只负责强制进下载模式。
part("J3", "PROG G/BOOT/EN", ("Connector_Generic", "Conn_01x03"), ("thermo", "PROG_1x03_LOCK"), "",
     {"1": GND, "2": "BOOT", "3": "EN"}, (35.0, 42.0, 0), note="不贴件，排针压接")
for i, (net, x, y) in enumerate([("3V3", 41, 42), ("VBAT", 44, 42), ("TXD0", 13, 67.5), ("RXD0", 16, 67.5)]):
    part(f"TP{i + 1}", net,
         ("Connector", "TestPoint"), ("TestPoint", "TestPoint_Pad_D1.0mm"), "", {"1": net}, (x, y, 0))

# ================= V2.1 布局（2026-11-25 用户 11 条规则，不改网表/引脚） =================
# U1 左移 8mm（天线两侧各留 ≥5mm 净空，远离屏 FPC 宽段 px36~73）；J2 内收 5mm 匹配屏 FPC 长度；
# 去耦电容贴近对应引脚；ADC 分压贴在 IO1(39 脚) 旁；TP 就近；三键间距 8→7 并右移，离电池框 ≥2.6mm。
U1X, U1Y = 23.0, 57.6                     # U1 中心（旋转 180°，天线朝板底边）
J2X, J2Y = 66.5, 63.0
V21 = {
    "U1": (U1X, U1Y, 180),
    # 3V3 去耦：紧贴 2 脚(3V3)/1 脚(GND)
    "C6": (U1X + 10.55, 65.73, 270), "C5": (U1X + 12.15, 65.55, 270),
    # LDO：输出 5 脚朝 C5/C6，输入电容 C3 贴 3 脚，输出电容 C4 贴 5 脚
    "U3": (U1X + 15.4, 65.1, 90), "C3": (U1X + 18.1, 65.1, 90), "C4": (U1X + 14.5, 62.5, 0),
    "C8": (U1X + 10.55, 62.7, 270), "R7": (39.0, 45.0, 90),
    # 32.768k 晶振（同 V2.0 相对位置）
    "Y1": (U1X + 12.5, 56.5, 90), "C9": (U1X + 14.5, 59.0, 0), "C10": (U1X + 14.5, 54.0, 0),
    "R12": (U1X - 11.4, 50.0, 0),
    "R8": (U1X - 5.72, 46.0, 270), "R9": (U1X - 4.45, 46.0, 270),
    # 电池 ADC：R5/R6/C7 紧贴 39 脚，ADC 走线 <3mm，下方 B 面整块地（gen_pcb 禁布）
    "R5": (9.4, 64.4, 270), "R6": (10.6, 64.4, 90), "C7": (11.8, 64.4, 90),
    "TP3": (8.6, 60.4, 0), "TP4": (11.0, 59.0, 0),          # TXD0/RXD0 紧贴 37/36 脚
    "TP1": (U1X + 20.0, 62.0, 0), "TP2": (53.6, 41.6, 0),       # 3V3 在 LDO 旁、VBAT 在电池焊盘旁
    "U2": (2.6, 60.0, 90), "C11": (2.6, 58.0, 180),
    "C22": (2.9, 47.8, 180),
    # USB/充电：C1 贴 U4 VBUS 脚，C2 贴 VBAT 脚；USB 插入检测分压放 J1 旁
    "C1": (80.0, 49.85, 0), "C2": (80.3, 52.4, 0), "R3": (74.6, 49.85, 180),
    "R17": (83.6, 50.6, 90), "R18": (85.0, 50.6, 90),
    # 功放去耦贴 7/8 脚；LS1 转 180° 让 +/− 与 U5 的 9/10 脚同序（不交叉）
    "C24": (73.2, 41.5, 0), "C23": (75.0, 40.2, 0), "LS1": (70.0, 38.0, 180),
    # 屏：J2 及去耦/升压
    "J2": (J2X, J2Y, 0), "C15": (70.25, J2Y - 4.5, 90),
    "R13": (70.0, J2Y - 8.0, 90), "R14": (71.4, J2Y - 8.0, 90),
}
for ref, x in [("C21", 55.0), ("C20", 56.5), ("C19", 58.0), ("C13", 59.5), ("C18", 61.0), ("C17", 62.5), ("C16", 64.0)]:
    V21[ref] = (x, J2Y - 8.0, 90)
for i, (sw, r) in enumerate([("SW1", "R10"), ("SW2", "R11"), ("SW3", "R19")]):
    x = 69.0 + 7.0 * i
    V21[sw] = (x, 2.3, 180); V21[r] = (x + 2.6, 5.7, 90)
for p in PARTS:
    if p["ref"] in V21:
        p["pos"] = V21[p["ref"]]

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
