#include "gfx.h"
#include "board.h"
#include <string.h>

#define STRIDE (EPD_W / 8)

void gfx_clear(uint8_t *fb) { memset(fb, 0xFF, STRIDE * EPD_H); }

void gfx_pixel(uint8_t *fb, int x, int y, int black)
{
    if (x < 0 || y < 0 || x >= EPD_W || y >= EPD_H) return;
    uint8_t m = 0x80 >> (x & 7);
    if (black) fb[y * STRIDE + (x >> 3)] &= ~m;
    else fb[y * STRIDE + (x >> 3)] |= m;
}

void gfx_rect(uint8_t *fb, int x, int y, int w, int h, int black)
{
    for (int j = y; j < y + h; j++)
        for (int i = x; i < x + w; i++) gfx_pixel(fb, i, j, black);
}

void gfx_frame(uint8_t *fb, int x, int y, int w, int h, int t)
{
    gfx_rect(fb, x, y, w, t, 1); gfx_rect(fb, x, y + h - t, w, t, 1);
    gfx_rect(fb, x, y, t, h, 1); gfx_rect(fb, x + w - t, y, t, h, 1);
}

void gfx_circle(uint8_t *fb, int cx, int cy, int r, int fill, int t)
{
    for (int y = -r; y <= r; y++)
        for (int x = -r; x <= r; x++) {
            int d = x * x + y * y;
            if (d <= r * r && (fill || d > (r - t) * (r - t))) gfx_pixel(fb, cx + x, cy + y, 1);
        }
}

static const char *utf8_next(const char *s, uint32_t *cp)
{
    const uint8_t *u = (const uint8_t *)s;
    if (u[0] < 0x80) { *cp = u[0]; return s + 1; }
    if ((u[0] & 0xE0) == 0xC0) { *cp = ((u[0] & 0x1F) << 6) | (u[1] & 0x3F); return s + 2; }
    if ((u[0] & 0xF0) == 0xE0) { *cp = ((u[0] & 0x0F) << 12) | ((u[1] & 0x3F) << 6) | (u[2] & 0x3F); return s + 3; }
    *cp = '?'; return s + 1;
}

static const glyph_t *find(const font_t *f, uint32_t cp)
{
    int lo = 0, hi = f->n - 1;
    while (lo <= hi) {
        int m = (lo + hi) / 2;
        if (f->g[m].cp == cp) return &f->g[m];
        if (f->g[m].cp < cp) lo = m + 1; else hi = m - 1;
    }
    return 0;
}

int gfx_text_width(const font_t *f, const char *s)
{
    int w = 0; uint32_t cp;
    while (*s) {
        s = utf8_next(s, &cp);
        const glyph_t *g = find(f, cp);
        w += g ? g->adv : f->line_h / 3;
    }
    return w;
}

int gfx_text(uint8_t *fb, const font_t *f, int x, int y, const char *s, int align)
{
    int w = gfx_text_width(f, s);
    if (align == 1) x -= w / 2; else if (align == 2) x -= w;
    uint32_t cp;
    while (*s) {
        s = utf8_next(s, &cp);
        const glyph_t *g = find(f, cp);
        if (!g) { x += f->line_h / 3; continue; }
        int bw = (g->w + 7) / 8;
        const uint8_t *b = f->bits + g->off;
        for (int j = 0; j < g->h; j++)
            for (int i = 0; i < g->w; i++)
                if (b[j * bw + i / 8] & (0x80 >> (i & 7))) gfx_pixel(fb, x + g->xoff + i, y + g->yoff + j, 1);
        x += g->adv;
    }
    return w;
}
