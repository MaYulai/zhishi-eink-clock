# -*- coding: utf-8 -*-
"""生成墨水屏用的位图字库 main/fonts.c / fonts.h（1bpp，按行，每行按字节对齐）。
大数字用 Bahnschrift SemiBold Condensed，中文和小字用微软雅黑。
用法：python -X utf8 tools/gen_fonts.py"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "..", "main")
WINF = "C:/Windows/Fonts/"

CJK = "室外月日周一二三四五六最高低上午下配网模式请用手机连接热点浏览器打开同步时间失败成功长按设置键正在中电量不足充"
ASCII = "".join(chr(c) for c in range(32, 127))
GB1 = "".join(bytes([a, b]).decode("gb2312") for a in range(0xB0, 0xD8) for b in range(0xA1, 0xFF)
              if not (a == 0xD7 and b > 0xF9))   # GB2312 一级汉字 B0A1~D7F9


def bahn(size, var=b"SemiBold Condensed"):
    f = ImageFont.truetype(WINF + "bahnschrift.ttf", size)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


FONTS = [  # 名字, 字体, 字符集
    ("font_time", bahn(150), "0123456789:-"),
    ("font_mid", bahn(86), "0123456789.-"),
    ("font_unit", bahn(26, b"SemiBold"), "°CF%RH"),
    ("font_s", ImageFont.truetype(WINF + "msyhbd.ttc", 20), ASCII + CJK + "°"),
    ("font_xs", ImageFont.truetype(WINF + "msyh.ttc", 15), ASCII + CJK + "°"),
    # 底部“北京今日 …”一行与低电量提示：18px，含 GB2312 一级常用字 3755 个（任意城市名都能显示）
    ("font_od", ImageFont.truetype(WINF + "msyh.ttc", 18), ASCII + CJK + "°，" + GB1),
]


def glyph(font, ch):
    asc, desc = font.getmetrics()
    l, t, r, b = font.getbbox(ch)
    adv = int(round(font.getlength(ch)))
    w, h = max(r - l, 1), max(b - t, 1)
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((-l, -t), ch, font=font, fill=255)
    im = im.point(lambda v: 255 if v >= 110 else 0).convert("1")
    bw = (w + 7) // 8
    data = bytearray(bw * h)
    px = im.load()
    for y in range(h):
        for x in range(w):
            if px[x, y]:
                data[y * bw + x // 8] |= 0x80 >> (x % 8)
    # yoff：位图顶相对基线（负数向上）
    return dict(cp=ord(ch), w=w, h=h, xoff=l, yoff=t - asc, adv=adv, data=bytes(data), img=im)


def main():
    c_lines = ['// 由 tools/gen_fonts.py 生成，勿手改', '#include "fonts.h"', ""]
    h_lines = ["// 由 tools/gen_fonts.py 生成，勿手改", "#pragma once", "#include <stdint.h>", "",
               "typedef struct { uint32_t cp; uint32_t off; uint8_t w, h; int8_t xoff, yoff; uint8_t adv; } glyph_t;",
               "typedef struct { const glyph_t *g; uint16_t n; const uint8_t *bits; uint8_t line_h; } font_t;", ""]
    total = 0
    preview = {}
    for name, font, chars in FONTS:
        chars = sorted(set(chars))
        gs, blob = [], bytearray()
        for ch in chars:
            g = glyph(font, ch)
            g["off"] = len(blob); blob += g["data"]; gs.append(g)
            preview[(name, ch)] = g
        if name == "font_time":   # 大时间的冒号与数字竖直居中（Bahnschrift 的冒号偏下）
            d = next(g for g in gs if g["cp"] == ord("0")); c = next(g for g in gs if g["cp"] == ord(":"))
            c["yoff"] += round((d["yoff"] + d["h"] / 2) - (c["yoff"] + c["h"] / 2))
        assert len(blob) < (1 << 31), name
        total += len(blob)
        c_lines.append(f"static const uint8_t {name}_bits[{len(blob)}] = {{")
        for i in range(0, len(blob), 24):
            c_lines.append("  " + ",".join(f"0x{b:02x}" for b in blob[i:i + 24]) + ",")
        c_lines.append("};")
        c_lines.append(f"static const glyph_t {name}_g[{len(gs)}] = {{")
        for g in gs:
            c_lines.append(f"  {{0x{g['cp']:x},{g['off']},{g['w']},{g['h']},{g['xoff']},{g['yoff']},{g['adv']}}},")
        c_lines.append("};")
        asc, desc = font.getmetrics()
        c_lines.append(f"const font_t {name} = {{{name}_g, {len(gs)}, {name}_bits, {asc + desc}}};")
        c_lines.append("")
        h_lines.append(f"extern const font_t {name};")
    open(os.path.join(MAIN, "fonts.c"), "w", encoding="utf-8").write("\n".join(c_lines))
    open(os.path.join(MAIN, "fonts.h"), "w", encoding="utf-8").write("\n".join(h_lines) + "\n")
    print("字库字节数", total)


if __name__ == "__main__":
    main()
