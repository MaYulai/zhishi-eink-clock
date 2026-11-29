# -*- coding: utf-8 -*-
"""知时温湿度时钟 BOM 成本核算。
价格来源：JLC/LCSC 元件库（jlcsearch.tscircuit.com 镜像，美元，10 片档），2026-11-21 查询。
汇率按 7.1 折人民币；立创国内站一般更便宜，这里算的是偏高的上限。
输出：out/bom_20261121.csv（Excel 可直接打开）"""
import csv, os
RATE = 7.1
# 位号, 名称, 型号, LCSC, 每板数量, 单价USD@10, 库类型, 备注
BOM = [
 ("U1","WiFi 模组","ESP32-C3-MINI-1-H4X","C41349510",1,2.7549,"扩展","内置 4MB Flash、PCB 天线；GPIO18/19 直连 Type-C 烧录"),
 ("U2","温湿度传感器","SHT40-AD1B-R3","C2848306",1,1.5651,"扩展","±0.2℃/±1.8%RH；备选 AHT20 C2757850 $0.68"),
 ("U3","LDO 3.3V","RT9080-33GJ5","C841192",1,0.1211,"扩展","静态电流 2µA，600mA"),
 ("U4","锂电充电","TP4054-42-SOT25R","C32574",1,0.1484,"扩展(优选)","充电电流 300mA"),
 ("J1","Type-C 母座","TYPE-C 16PIN 2MD(073)","C2765186",1,0.0742,"扩展","左侧出口；CC 各 5.1k 下拉"),
 ("J2","FPC 座 24P 0.5mm","0.5-24P XJH2.0 043","C5373439",1,0.0838,"扩展","接 GDEY042T81，触点方向画板时核对"),
 ("SW1,SW2","侧按按键","K2-1114SA-A4SW-06","C136662",2,0.1798,"扩展","顶面两键；SW1 兼 BOOT(GPIO9)"),
 ("Q1","MOS（墨水屏升压）","AO3400A","C20917",1,0.0846,"基础",""),
 ("D1-D3","肖特基（墨水屏升压）","B5819W","C2685454",3,0.0201,"扩展",""),
 ("L1","电感 10µH 1A 0805","MTQH201210S100MBT","C17701180",1,0.0989,"扩展","墨水屏升压电感"),
 ("LED1","充电指示灯 0603","绿色 0603","基础库",1,0.01,"基础",""),
 ("R/C","阻容约 35 颗","0402/0603","基础库",35,0.006,"基础","去耦、上拉、分压、墨水屏驱动电容"),
]
OFF = [  # 板外，每套
 ("墨水屏","GDEY042T81 4.2寸","淘宝/立创商城",45.0,"估价 ¥40–50，下单前再核"),
 ("锂电池","603562 带保护板+引线","淘宝",10.0,"估价 ¥8–12"),
 ("磁铁","Φ10×1.5 N52 ×2","淘宝",0.6,""),
 ("外壳","PLA 约 30 g","公司打印机",3.0,""),
]
ONCE = [("PCB 10 片（2 层 1.0mm 95×81）",35.0),("贴片工程费+钢网（估）",80.0),("快递/杂项",20.0)]

per_board = sum(q*p for *_,q,p,_,_ in [(b[0],b[1],b[2],b[3],b[4],b[5],b[6],b[7]) for b in BOM]) * RATE
sensor_alt = per_board - (1.5651-0.6785)*RATE
off_set = sum(o[3] for o in OFF)
once = sum(o[1] for o in ONCE)
ext_kinds = sum(1 for b in BOM if b[6].startswith("扩展"))

out = os.path.join(os.path.dirname(__file__), "..", "out", "bom_20261121.csv")
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["位号","名称","型号","LCSC 编号","每板数量","单价 USD@10","每板 ¥","库类型","备注"])
    for r in BOM:
        w.writerow([r[0],r[1],r[2],r[3],r[4],r[5],round(r[4]*r[5]*RATE,2),r[6],r[7]])
    w.writerow([]); w.writerow(["","板上元件合计/板","","","","",round(per_board,1)])
    w.writerow([]); w.writerow(["板外（每套）","型号","来源","¥","备注"])
    for o in OFF: w.writerow(list(o))
    w.writerow([]); w.writerow(["一次性费用","¥"])
    for o in ONCE: w.writerow(list(o))

def plan(name, n_smt, n_set, pb):
    tot = n_smt*pb + n_set*off_set + once
    print(f"{name:34} 贴{n_smt}片 整机{n_set}套  元件{n_smt*pb:6.0f}  板外{n_set*off_set:5.0f}  一次性{once:4.0f}  合计 ¥{tot:5.0f}")
print(f"板上元件/板 ¥{per_board:.1f}（SHT40），¥{sensor_alt:.1f}（AHT20）；扩展料 {ext_kinds} 种；板外/套 ¥{off_set:.1f}；一次性 ¥{once:.0f}")
plan("A 原计划：贴 10 片，SHT40", 10, 5, per_board)
plan("B 贴 10 片，换 AHT20", 10, 5, sensor_alt)
plan("C PCB 10 片只贴 5 片，SHT40", 5, 5, per_board)
plan("D PCB 10 片只贴 5 片，AHT20", 5, 5, sensor_alt)
