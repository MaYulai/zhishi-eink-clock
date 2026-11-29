# -*- coding: utf-8 -*-
"""DSN 加线宽分类 + 45° 限制 → Freerouting 自动布线 → 生成 SES。
用法：python -X utf8 route.py [passes]   （之后跑 gen_pcb.py finish 导回）"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DSN = os.path.join(HERE, "route", "thermo_clock.dsn")
DSN2 = os.path.join(HERE, "route", "thermo_clock_pw.dsn")
SES = os.path.join(HERE, "route", "thermo_clock.ses")
FR = "C:/Users/myl/Claude_Work/tools/freerouting"
JAVA = next(os.path.join(FR, d, "bin", "java.exe") for d in os.listdir(FR) if d.startswith("jdk"))
# V2.1 线宽：电源 0.5（进细间距焊盘时 Freerouting 自动收窄 automatic_neckdown），升压/屏偏压 0.3，
# GND 主要靠铺铜，走线只为保证连通用 0.3；电池 ADC 线加大间距 0.3 让地铜把它包起来
CLASSES = [("power", ["VBUS", "VBAT", "3V3", "EPD_SW", "EPD_RESE", "SPK_P", "SPK_N"], 500, 150),
           ("mid", ["GND", "PREVGH", "PREVGL", "EPD_NEG", "MIC_PWR"], 300, 150),
           ("adc", ["VBAT_ADC"], 250, 300)]
NL = "\n"

s = open(DSN, encoding="utf-8").read()
m = re.search(r"\(class kicad_default(.*?)\(circuit", s, re.S)
names = m.group(1).split()
special = {n for _, ns, _, _ in CLASSES for n in ns}
s = s[:m.start()] + "(class kicad_default " + " ".join(n for n in names if n not in special) + NL + "      (circuit" + s[m.end():]
i = s.index("(class kicad_default")
j = s.index(NL + "    )", i) + len(NL + "    )")
via = re.search(r'use_via "([^"]+)"', s).group(1)
add = ""
for cname, ns, w, c in CLASSES:
    ns = [n for n in ns if n in names]
    add += (NL + f"    (class {cname} " + " ".join(ns) + NL + f'      (circuit (use_via "{via}"))' + NL +
            f"      (rule (width {w}) (clearance {c}))" + NL + "    )")
s = s[:j] + add + s[j:]
k = s.index("(structure") + len("(structure")          # 只许 0/45/90° 方向走线
s = s[:k] + NL + "    (snap_angle fortyfive_degree)" + s[k:]
open(DSN2, "w", encoding="utf-8").write(s)
print("classes:", [(c, w) for c, _, w, _ in CLASSES])

passes = sys.argv[1] if len(sys.argv) > 1 else "100"
cmd = [JAVA, "-jar", os.path.join(FR, "freerouting.jar"), "-de", DSN2, "-do", SES, "-mp", passes,
       f"--router.max_passes={passes}", "--router.optimizer.enabled=false", "--router.automatic_neckdown=true",
       "--gui.enabled=false"]
print(" ".join(cmd))
r = subprocess.run(cmd, capture_output=True, text=True, timeout=3000)
open(os.path.join(HERE, "route", "freerouting.log"), "w", encoding="utf-8").write(r.stdout + "\n" + r.stderr)
print(r.stdout[-1500:])
print("SES exists:", os.path.exists(SES))
