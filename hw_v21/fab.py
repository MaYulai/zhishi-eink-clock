# -*- coding: utf-8 -*-
"""导出下单文件到 ../out/fab_v21/：Gerber+钻孔 zip、嘉立创格式 BOM 与 CPL（坐标）。
用法：python -X utf8 fab.py"""
import csv, os, shutil, subprocess, zipfile
import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = "C:/Users/myl/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe"
PCB = os.path.join(HERE, "thermo_clock.kicad_pcb")
OUT = os.path.join(HERE, "..", "out", "fab_v21")
GER = os.path.join(OUT, "gerber")
# 用户自购、不让嘉立创贴的料（2026-11-22：ESP32-S3 模组淘宝自购）。会多出一套 *_不贴U1 的 BOM/CPL
SELF_SUPPLIED = ["U1"]


def run(*a):
    r = subprocess.run([CLI, *a], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr)
    return r


def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(GER)
    run("pcb", "export", "gerbers", "--layers", "F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask", "--use-drill-file-origin", "-o", GER + "/", PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2",
        "-o", GER + "/", PCB)
    z = os.path.join(OUT, "ZhiShi_V2.1_gerber.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in os.listdir(GER): zf.write(os.path.join(GER, f), f)
    pos = os.path.join(OUT, "pos_raw.csv")
    run("pcb", "export", "pos", "--side", "front", "--format", "csv", "--units", "mm", "--exclude-dnp",
        "--use-drill-file-origin", "-o", pos, PCB)
    by_ref = {p["ref"]: p for p in D.PARTS}
    rows = list(csv.DictReader(open(pos, encoding="utf-8")))
    for excl, suf in ((set(), ""), (set(SELF_SUPPLIED), "_不贴" + "+".join(SELF_SUPPLIED))):
        # CPL：嘉立创格式
        with open(os.path.join(OUT, f"ZhiShi_V2.1_CPL{suf}.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for r in rows:
                p = by_ref.get(r["Ref"])
                if not p or not p["lcsc"] or r["Ref"] in excl: continue
                w.writerow([r["Ref"], f'{float(r["PosX"]):.3f}mm', f'{float(r["PosY"]):.3f}mm', "Top", f'{float(r["Rot"]) % 360:.0f}'])
        # BOM：按 LCSC 合并
        groups = {}
        for p in D.PARTS:
            if not p["lcsc"] or p["ref"] in excl: continue
            k = next((g for g in groups if g[2] == p["lcsc"]), None) or (p["value"] if p["value"].isascii() else "K2-1114SA" if p["lcsc"] == "C136662" else p["value"], f'{p["fp"][1]}', p["lcsc"])
            groups.setdefault(k, []).append(p["ref"])
        with open(os.path.join(OUT, f"ZhiShi_V2.1_BOM{suf}.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #", "数量/板"])
            for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda x: x[1][0]):
                w.writerow([val, ",".join(refs), fp, lcsc, len(refs)])
        print(f"BOM{suf or '（全贴）'}：{len(groups)} 种 / 每板 {sum(len(v) for v in groups.values())} 颗")
    os.remove(pos)
    print(f"导出完成：{z}")


if __name__ == "__main__":
    main()
