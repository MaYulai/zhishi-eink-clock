# -*- coding: utf-8 -*-
"""知时 V2 整机 BOM（Excel）：A 贴片元件（嘉立创 SMT）+ B 手焊/装配电子件 + C 结构件与耗材 + D 工具，
含每套用量、本次采购量（贴 5 板、整机 5 套）、估价、来源和连接方法。
贴片部分读 out/bom_V2_<日期>.csv（bom_cost_v2.py 生成，含单价）。用法：python -X utf8 src/full_bom.py"""
import csv, glob, os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, "..", "out")
N_PCBA, N_SET = 5, 5          # 2026-11-22 用户淘宝已买 5 套屏/电池/喇叭/模组
src = sorted(glob.glob(os.path.join(OUTD, "bom_V2_*.csv")))[-1]

rows_a = []
for r in csv.reader(open(src, encoding="utf-8-sig")):
    if len(r) >= 8 and r[2].startswith("C") and r[3].isdigit():
        des, name, code, q, usd, cny, lib, mfr = r[:8]
        unit = float(cny) / int(q) if cny else None
        if des == "U1":      # 淘宝自购，不让嘉立创贴
            rows_b_u1 = ["B 手焊/装配", "U1", "ESP32-S3 模组（自购）", mfr, code, 1, N_PCBA, 13.0, "淘宝 ¥13（已买；收货核对丝印 N16R8）",
                         "嘉立创用 *_不贴U1 的 BOM/CPL 下单；模组自己焊（底部 GND 大焊盘需热风枪/加热台）或寄嘉立创客供料"]
            continue
        rows_a.append(["A 贴片", des, name, mfr, code, int(q), int(q) * N_PCBA, unit, "嘉立创 SMT（" + lib + "库）", "随 PCB 贴片"])

# 分类, 位号/位置, 名称, 型号/规格, 立创编号, 每套用量, 本次采购, 单价¥, 来源, 连接/装配
rows_b = [rows_b_u1,
    ["B 手焊/装配", "J2", "墨水屏", "GDEY042T81 4.2 寸 400×300 SSD1683", "", 1, N_SET, 75.0, "淘宝 大连佳显官方店 ¥75（已买）",
     "屏 FPC 插入 J2（24P 0.5mm 上下双面接，触点朝哪面都能接通），锁扣压下；屏背贴泡棉后放进前壳窗口"],
    ["B 手焊/装配", "BT1（+/− 焊盘）", "锂电池", "603562 3.7V 约 1200mAh，带保护板，红黑引线 ≥50mm（不要端子或剪掉）", "", 1, N_SET, 13.0, "淘宝 ¥13（已买）",
     "红线焊 BT1“+”（VBAT），黑线焊“−”（GND）；电池用双面胶贴在 PCB 丝印“BATTERY”框内（元件面）。先焊电池再插 USB 测试"],
    ["B 手焊/装配", "LS1（+/− 焊盘）", "喇叭", "GSPK3020035PN-8R1.0W-L100（30×20×3.5，8Ω 1W，引线 100mm）", "C530556", 1, N_SET, 3.6, "淘宝 ¥3.6（已买）",
     "引线剪到约 30mm，红线焊 LS1“+”（SPK_P），黑线焊“−”（SPK_N）；喇叭出声面朝后盖，卡进后盖四角定位筋（自带前泡棉圈）"],
]
rows_c = [
    ["C 结构件", "", "前壳", "PLA，正面朝下打印（含 Logo、三键弹片、USB 口、麦克风孔）", "", 1, N_SET, 1.2, "公司拓竹 X2D", "切片 bambu-print/out/1122_1432_zhishi_case_v2b"],
    ["C 结构件", "", "后盖", "PLA，外表面朝下（含喇叭定位筋+出声孔、压 PCB 立柱、J3 导向套、磁铁窝）", "", 1, N_SET, 1.4, "公司拓竹 X2D", "四边卡扣扣进前壳"],
    ["C 结构件", "", "翻板支架", "PLA", "", 1, N_SET, 0.4, "公司拓竹 X2D", "销轴从背面卡入后盖铰轴孔"],
    ["C 结构件", "后盖磁铁窝 ×2", "磁铁", "钕铁硼 Φ10×1.5 N52", "", 2, N_SET * 2, 1.0, "淘宝 ¥1/个（已买）", "502/AB 胶粘入后盖内侧磁铁窝（可吸冰箱/铁面）"],
    ["C 结构件", "屏背面", "泡棉双面胶", "0.3mm 厚高粘泡棉胶 宽 5mm × 10m × 2 卷，剪 4 条贴成边框", "", 1, 1, 8.0, "淘宝 ¥8/2 卷（已买）", "贴在屏背与 PCB 之间，压紧屏、防晃"],
    ["C 结构件", "电池", "双面胶", "3M 4905 VHB 透明 0.5mm 厚，剪约 20×40mm", "", 1, 1, 4.5, "淘宝 ¥4.5/卷（已买）", "固定电池到 PCB"],
]
rows_d = [
    ["D 工具（不装机）", "J3（G/BOOT/EN）", "排针", "1×3P 2.54mm 直针", "", 0, 1, 0.1, "立创商城/手头有",
     "救砖用：壳上翻开支架，排针压进 J3 交错孔（免焊），BOOT 接 G 后上电进下载模式；平时程序走 Type-C"],
    ["D 工具（不装机）", "J1", "USB-C 数据线", "带数据线（不是只充电线）", "", 0, 1, 0, "手头有", "充电 + 烧录/串口日志"],
]
note_rows = [
    ["说明", "PCB 上不贴件的位置：BT1/LS1 是引线焊盘（电池、喇叭直接焊引线，没有插座）；J3 是烧录压接孔；TP1–TP4 是测试点（3V3/VBAT/TX/RX）；",
     "这些都没有贴片料，所以不在嘉立创 BOM/CPL 里。"],
    ["", f"本次采购：PCB 10 片、嘉立创贴 {N_PCBA} 片（不贴 U1）；模组/屏/电池/喇叭/磁铁/胶淘宝已买 {N_SET} 套（标“已买”的是实际价）；贴片元件按 JLC 库美元价×7.1 估，偏高。"],
]

wb = Workbook(); ws = wb.active; ws.title = "整机BOM_V2"
head = ["分类", "位号/位置", "名称", "型号/规格", "立创编号", "每套用量", "本次采购", "单价¥", "小计¥", "来源", "连接/装配"]
ws.append(["知时 ZHISHI V2 整机 BOM（2026-11-22）"]); ws["A1"].font = Font(bold=True, size=14)
ws.append(head)
thin = Side(style="thin", color="999999")
fill = {"A": "EAF2FB", "B": "FFF4E5", "C": "EEF7EE", "D": "F3F3F3"}
total = 0.0
for row in rows_a + rows_b + rows_c + rows_d:
    sub = round(row[6] * row[7], 2) if row[7] is not None else None
    if sub: total += sub
    ws.append(row[:8] + [sub] + row[8:])
    for c in ws[ws.max_row]:
        c.fill = PatternFill("solid", fgColor=fill[row[0][0]])
ws.append([]); ws.append(["", "", "合计（估）", "", "", "", "", "", round(total, 0)])
ws[ws.max_row][2].font = ws[ws.max_row][8].font = Font(bold=True)
ws.append([])
for r in note_rows: ws.append(r)
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
for c in ws[2]: c.font = Font(bold=True)
for col, w in zip("ABCDEFGHIJK", [12, 18, 14, 40, 11, 8, 8, 8, 9, 18, 60]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A3"
out = os.path.join(OUTD, "整机BOM_V2.xlsx")
wb.save(out)
print(out, "合计约 ¥%.0f（不含 PCB/SMT 一次性费用）" % total)
