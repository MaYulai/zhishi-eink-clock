# -*- coding: utf-8 -*-
"""知时 V2（ESP32-S3 + 音频）BOM 成本核算。
板上元件：读 out/fab/ZhiShi_V2.0_BOM.csv（fab.py 导出，与贴片下单一致），逐个料号查 jlcsearch（JLC/LCSC 库镜像，
美元，小批量档）取单价和基础/扩展库属性。汇率 7.1；立创国内站一般更便宜，这里是偏高的上限。
输出：out/bom_V2_<日期>.csv；终端打印方案对比。用法：python -X utf8 src/bom_cost_v2.py"""
import csv, datetime, json, os, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BOM_CSV = os.path.join(HERE, "..", "out", "fab", "ZhiShi_V2.0_BOM.csv")
RATE = 7.1

# 板外（每套整机）：名称, 型号/说明, 来源, ¥, 备注
OFF = [
    ("墨水屏", "GDEY042T81 4.2 寸", "淘宝 大连佳显官方店", 75.0, "裸屏 ¥75（用户 2026-11-22 查）"),
    ("锂电池", "603562 带保护板+引线", "淘宝", 10.0, "估价 ¥8–12"),
    ("喇叭", "GSPK3020035PN-8R1.0W-L100 (C530556)", "立创商城", None, "引线手焊 LS1；单价下面查"),
    ("磁铁", "Φ10×1.5 N52 ×2", "淘宝", 0.6, ""),
    ("泡棉胶/双面胶", "屏背泡棉 + 电池双面胶", "淘宝", 1.0, ""),
    ("外壳", "PLA 约 32 g", "公司 X2D", 3.0, ""),
]
# 一次性（嘉立创，估）：PCB 打样、SMT 工程费/钢网、扩展库换料费按种类、快递
PCB_10 = 35.0          # 2 层 1.0mm 88×74 十片（≤100×100 常有免费/低价活动）
SMT_SETUP = 80.0       # 工程费 + 钢网（估）
EXT_FEE = 3.0          # 每种扩展库元件换料费（估，立创 ¥3/种 量级）
SHIP = 20.0


def query(code):
    u = f"https://jlcsearch.tscircuit.com/api/search?q={code}&limit=5"
    d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
    for c in d.get("components", []):
        if f"C{c['lcsc']}" == code:
            return c
    return None


def main():
    rows = list(csv.DictReader(open(BOM_CSV, encoding="utf-8-sig")))
    out_rows, per_board, ext_kinds, missing = [], 0.0, 0, []
    for r in rows:
        code, qty = r["JLCPCB Part #"], int(r["数量/板"])
        c = query(code); time.sleep(0.5)
        if not c or c.get("price") is None:
            missing.append(code); price, basic = None, None
        else:
            price, basic = float(c["price"]), bool(c.get("is_basic") or c.get("is_preferred"))
        if basic is False: ext_kinds += 1
        cny = None if price is None else round(qty * price * RATE, 2)
        if cny: per_board += cny
        out_rows.append([r["Designator"], r["Comment"], code, qty, price, cny,
                         "基础" if basic else ("扩展" if basic is False else "?"), c["mfr"] if c else ""])
    spk = query("C530556")
    spk_cny = round(float(spk["price"]) * RATE, 2) if spk and spk.get("price") else 6.0
    off = [(a, b, s, spk_cny if p is None else p, n) for a, b, s, p, n in OFF]
    off_set = sum(o[3] for o in off)
    once = PCB_10 + SMT_SETUP + EXT_FEE * ext_kinds + SHIP

    today = datetime.date.today().strftime("%Y%m%d")
    out = os.path.join(HERE, "..", "out", f"bom_V2_{today}.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["位号", "名称", "LCSC 编号", "每板数量", "单价 USD", "每板 ¥", "库类型", "厂家型号"])
        w.writerows(out_rows)
        w.writerow([]); w.writerow(["", "板上元件合计/板", "", "", "", round(per_board, 1)])
        w.writerow([]); w.writerow(["板外（每套）", "型号", "来源", "¥", "备注"]); w.writerows(off)
        w.writerow([]); w.writerow(["一次性费用", "¥"])
        w.writerows([["PCB 10 片", PCB_10], ["SMT 工程费+钢网（估）", SMT_SETUP],
                     [f"扩展库换料费 {ext_kinds} 种 × ¥{EXT_FEE:.0f}（估）", EXT_FEE * ext_kinds], ["快递/杂项", SHIP]])
    print(f"板上元件/板 ¥{per_board:.1f}；扩展库 {ext_kinds} 种；板外/套 ¥{off_set:.1f}（喇叭 ¥{spk_cny}）；一次性 ¥{once:.0f}")
    if missing: print("没查到价格:", missing)
    for name, n_smt, n_set in [("A 贴 10 片，整机 5 套", 10, 5), ("C PCB 10 片只贴 5 片，整机 5 套（原定方案）", 5, 5)]:
        tot = n_smt * per_board + n_set * off_set + once
        print(f"{name:30}  元件 {n_smt * per_board:5.0f}  板外 {n_set * off_set:4.0f}  一次性 {once:4.0f}  合计 ¥{tot:5.0f}")
    print("输出", os.path.abspath(out))


if __name__ == "__main__":
    main()
