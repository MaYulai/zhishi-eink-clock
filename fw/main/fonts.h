// 由 tools/gen_fonts.py 生成，勿手改
#pragma once
#include <stdint.h>

typedef struct { uint32_t cp; uint32_t off; uint8_t w, h; int8_t xoff, yoff; uint8_t adv; } glyph_t;
typedef struct { const glyph_t *g; uint16_t n; const uint8_t *bits; uint8_t line_h; } font_t;

extern const font_t font_time;
extern const font_t font_mid;
extern const font_t font_set;
extern const font_t font_unit;
extern const font_t font_s;
extern const font_t font_xs;
extern const font_t font_od;
