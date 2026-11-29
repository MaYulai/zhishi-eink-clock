# -*- coding: utf-8 -*-
"""核对：KiCad 导出的网表（从原理图或 PCB）与 design.py 的连接是否完全一致。
按“引脚分组”比较（导线连成的网络名字可以是自动名 Net-(...)），有名字的网络再核对名字。
用法：python -X utf8 check_net.py out_net.net"""
import sys, re
import design as D

txt = open(sys.argv[1], encoding="utf-8").read()
got = {}
body = txt[txt.index("(nets"):]
for blk in re.split(r"\(net\s*\(code", body)[1:]:
    name = re.search(r'\(name "([^"]*)"\)', blk).group(1).lstrip("/")
    nodes = set(re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk))
    nodes = {n for n in nodes if not n[0].startswith("#")}
    if nodes:
        got.setdefault(name, set()).update(nodes)
want = {k: frozenset(v) for k, v in D.nets().items()}
got_by_pins = {frozenset(v): k for k, v in got.items()}
ok = True
for k, pins in sorted(want.items()):
    if pins in got_by_pins:
        g = got_by_pins[pins]
        auto = g.startswith(("Net-(", "unconnected-"))
        if not auto and g != k:
            print("网络名不同", k, "→", g); ok = False
        continue
    ok = False
    # 找包含这些引脚的实际网络
    hit = {g: v for g, v in got.items() if v & pins}
    print("不一致", k, "应为", sorted(pins), "| 实际:", {g: sorted(v) for g, v in hit.items()})
for g, v in got.items():
    if frozenset(v) not in want.values() and len(v) > 1 and not any(v & w for w in want.values()):
        print("多余网络", g, sorted(v)); ok = False
print("网表一致" if ok else "有差异", "| 网络数", len(want))
