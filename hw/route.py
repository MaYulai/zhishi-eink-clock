# -*- coding: utf-8 -*-
"""DSN 加电源线宽 → Freerouting 自动布线 → 生成 SES。
用法：python -X utf8 route.py   （之后跑 gen_pcb.py finish 导回）"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DSN = os.path.join(HERE, "route", "thermo_clock.dsn")
DSN2 = os.path.join(HERE, "route", "thermo_clock_pw.dsn")
SES = os.path.join(HERE, "route", "thermo_clock.ses")
FR = "C:/Users/myl/Claude_Work/tools/freerouting"
JAVA = next(os.path.join(FR, d, "bin", "java.exe") for d in os.listdir(FR) if d.startswith("jdk"))
POWER = ["VBUS", "VBAT", "3V3", "GND", "EPD_SW", "PREVGH", "PREVGL", "EPD_NEG", "EPD_RESE", "SPK_P", "SPK_N"]

s = open(DSN, encoding="utf-8").read()
m = re.search(r"\(class kicad_default(.*?)\(circuit", s, re.S)
names = m.group(1).split()
keep = [n for n in names if n not in POWER]
new_default = "(class kicad_default " + " ".join(keep) + "\n      (circuit"
s = s[:m.start()] + new_default + s[m.end():]
# 在 default class 之后追加 power class
i = s.index("(class kicad_default")
j = s.index("\n    )", i) + len("\n    )")
via = re.search(r'use_via "([^"]+)"', s).group(1)
power = ("\n    (class power " + " ".join(POWER) +
         '\n      (circuit\n        (use_via "' + via + '")\n      )\n      (rule\n        (width 300)\n        (clearance 150)\n      )\n    )')
s = s[:j] + power + s[j:]
open(DSN2, "w", encoding="utf-8").write(s)
print("power class added:", POWER)

cmd = [JAVA, "-jar", os.path.join(FR, "freerouting.jar"), "-de", DSN2, "-do", SES, "-mp", "100", "--router.max_passes=100", "--router.optimizer.enabled=false", "--gui.enabled=false"]
print(" ".join(cmd))
r = subprocess.run(cmd, capture_output=True, text=True, timeout=3000)
open(os.path.join(HERE, "route", "freerouting.log"), "w", encoding="utf-8").write(r.stdout + "\n" + r.stderr)
print(r.stdout[-1500:])
print("SES exists:", os.path.exists(SES))
