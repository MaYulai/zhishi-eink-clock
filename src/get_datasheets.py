# -*- coding: utf-8 -*-
"""下载 V1/V2 全部立创料号的规格书到 in/datasheets/，并按约定存一份到笔记本（datasheet_save.py）。
链接来自 EasyEDA 元件接口（与 easyeda2kicad 同源）；只保留以 %PDF 开头的文件。
用法：python -X utf8 src/get_datasheets.py"""
import json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(HERE, "..", "in", "datasheets")
SAVE = r"C:\Users\myl\Claude_Work\tools\datasheet-save\datasheet_save.py"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Referer": "https://www.szlcsc.com/"}   # 立创文件服务器防盗链要 Referer（用户 2026-11-21 同意）

# (文件名用型号, 立创编号, 笔记本存档类别, 用途)
PARTS = [
    ("ESP32-S3-WROOM-1", "C2913202", "MCU与无线模组", "V2 主控"),
    ("ESP32-C3-MINI-1", "C41349510", "MCU与无线模组", "V1 主控"),
    ("MAX98357A", "C910544", "音频", "V2 I2S 功放"),
    ("MSM261DGT003", "C48227730", "音频", "V2 PDM 麦克风"),
    ("GSPK3020035PN-8R1.0W", "C530556", "音频", "V2 喇叭"),
    ("SHT40-AD1B", "C2848306", "传感器", "温湿度"),
    ("RT9080-33GJ5", "C841192", "电源_LDO", "3.3V LDO"),
    ("TP4054", "C32574", "电源_充电管理", "锂电充电"),
    ("AO3400A", "C20917", "分立器件_MOSFET", "屏升压开关管"),
    ("MBR0530", "C475718", "分立器件_二极管", "屏升压二极管"),
    ("AWL3225FP470MTF", "C2846230", "电感", "屏升压 47uH"),
    ("FC-135R_32.768kHz", "C32346", "晶振", "RTC 晶振"),
    ("TYPE-C-16PIN-2MD-073", "C2765186", "连接器", "USB-C"),
    ("FPC-05FB-24PH20", "C2856831", "连接器", "屏排线座 双面接"),
    ("K2-1114SA-A4SW-06", "C136662", "按键开关", "侧按键"),
    ("LED_0603_红", "C2286", "LED", "充电指示"),
    ("0402_5.1k", "C25905", "无源_电阻", ""), ("0402_3.3k", "C25890", "无源_电阻", ""),
    ("0402_1k", "C11702", "无源_电阻", ""), ("0402_10k", "C25744", "无源_电阻", ""),
    ("0402_100k", "C25741", "无源_电阻", ""), ("0402_1M", "C26083", "无源_电阻", ""),
    ("0603_2.2R", "C22939", "无源_电阻", ""),
    ("0402_100nF", "C1525", "无源_电容", ""), ("0402_18pF", "C1549", "无源_电容", ""),
    ("0603_1uF", "C15849", "无源_电容", ""), ("0603_10uF", "C19702", "无源_电容", ""),
    ("0805_4.7uF_25V", "C1779", "无源_电容", ""), ("0805_22uF", "C45783", "无源_电容", ""),
]


def link(code):
    u = f"https://easyeda.com/api/products/{code}/components?version=6.4.19.5"
    t = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "ignore")
    m = re.search(r'"link":"(https:[^"]+?)"', t)
    if not m: return None
    u = m.group(1).replace("\\/", "/")
    if u.lower().endswith(".pdf"): return u
    # 另一种：link 指向立创规格书网页（item.szlcsc.com/datasheet/.../id.html），PDF 地址在网页里
    page = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "ignore")
    m = re.search(r'https?://atta\.szlcsc\.com/[^"\'\s]+?\.pdf', page)
    return m.group(0) if m else None


def main():
    os.makedirs(DST, exist_ok=True)
    ok, bad = [], []
    for name, code, cat, use in PARTS:
        fn = f"{name}_{code}.pdf"
        path = os.path.join(DST, fn)
        if not (os.path.exists(path) and open(path, "rb").read(4) == b"%PDF"):
            try:
                time.sleep(20)                      # EasyEDA 接口连续请求会被 CloudFront 限流（403）
                u = link(code)
                if not u: raise RuntimeError("接口无规格书链接")
                data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
                if data[:4] != b"%PDF": raise RuntimeError("下载到的不是 PDF")
                open(path, "wb").write(data)
            except Exception as e:
                bad.append((fn, str(e))); print("失败", fn, e); continue
            time.sleep(1)
        r = subprocess.run([sys.executable, "-X", "utf8", SAVE, "save", path, cat, fn], capture_output=True, text=True)
        ok.append(fn); print("OK", fn, os.path.getsize(path) // 1024, "KB |", (r.stdout + r.stderr).strip().splitlines()[-1:] )
    print(f"\n成功 {len(ok)}，失败 {len(bad)}")
    for f, e in bad: print("  失败:", f, e)


if __name__ == "__main__":
    main()
