// 1bpp 帧缓冲绘图（1=白，0=黑，与 SSD1683 RAM 一致）
#pragma once
#include <stdint.h>
#include "fonts.h"

void gfx_clear(uint8_t *fb);
void gfx_pixel(uint8_t *fb, int x, int y, int black);
void gfx_rect(uint8_t *fb, int x, int y, int w, int h, int black);
void gfx_frame(uint8_t *fb, int x, int y, int w, int h, int t);
void gfx_circle(uint8_t *fb, int cx, int cy, int r, int fill, int t);
// 在基线 y 处画 UTF-8 字符串，返回宽度；align: 0 左, 1 中, 2 右
int gfx_text(uint8_t *fb, const font_t *f, int x, int y, const char *s, int align);
int gfx_text_width(const font_t *f, const char *s);
