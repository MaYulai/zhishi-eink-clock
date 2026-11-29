// 屏幕布局（400x300），与效果图 v3 一致：日期/图标 | 大时间 | 温度 · 湿度（带今日最高最低）
#include "ui.h"
#include "gfx.h"
#include "fonts.h"
#include <stdio.h>
#include <stdlib.h>

static const char *WK[] = {"周日", "周一", "周二", "周三", "周四", "周五", "周六"};

static float conv(float c, bool f) { return f ? c * 9.0f / 5.0f + 32.0f : c; }

static void icon_wifi(uint8_t *fb, int x, int y)
{
    // 三段弧简化为同心圆环的上半部 + 点
    for (int r = 4; r <= 12; r += 4)
        for (int dx = -r; dx <= r; dx++)
            for (int dy = -r; dy <= 0; dy++) {
                int d = dx * dx + dy * dy;
                if (d <= r * r && d > (r - 2) * (r - 2) && dy < -abs(dx) / 2) gfx_pixel(fb, x + dx, y + dy, 1);
            }
    gfx_circle(fb, x, y + 1, 2, 1, 0);
}

static void icon_bat(uint8_t *fb, int x, int y, int lv)
{
    gfx_frame(fb, x, y, 30, 15, 2);
    gfx_rect(fb, x + 30, y + 4, 3, 7, 1);
    for (int i = 0; i < lv && i < 4; i++) gfx_rect(fb, x + 3 + i * 6, y + 3, 5, 9, 1);
}

static void icon_thermo(uint8_t *fb, int x, int y)
{
    gfx_frame(fb, x + 4, y, 8, 24, 2);
    gfx_circle(fb, x + 8, y + 28, 6, 1, 0);
    gfx_rect(fb, x + 7, y + 10, 3, 16, 1);
}

static void icon_drop(uint8_t *fb, int x, int y)
{
    for (int j = 0; j < 14; j++) {             // 上部尖角
        int hw = j * 7 / 13;
        gfx_rect(fb, x + 8 - hw, y + j, 2 * hw + 1, 1, 1);
    }
    gfx_circle(fb, x + 8, y + 18, 8, 1, 0);     // 下部圆肚
}

static void cell(uint8_t *fb, int x0, int x1, const char *val, const char *unit, const char *mm)
{
    gfx_text(fb, &font_mid, x0 + 26, 256, val, 0);
    gfx_text(fb, &font_unit, x1, 204, unit, 2);
    gfx_text(fb, &font_xs, x0, 290, mm, 0);
}

void ui_draw(uint8_t *fb, const ui_state_t *s)
{
    char b[48], m[64];
    gfx_clear(fb);

    if (s->page == 1) {   // 配网提示页
        gfx_text(fb, &font_s, 200, 70, "配网模式", 1);
        snprintf(b, sizeof b, "%s", s->ap_name);
        gfx_text(fb, &font_s, 200, 120, "请用手机连接热点", 1);
        gfx_text(fb, &font_s, 200, 160, b, 1);
        gfx_text(fb, &font_s, 200, 210, "浏览器打开 192.168.4.1", 1);
        gfx_text(fb, &font_xs, 200, 270, "长按设置键 3 秒可再次进入", 1);
        return;
    }

    // 顶栏：日期 星期 / WiFi / 电量
    if (s->time_ok) {
        snprintf(b, sizeof b, "%d月%d日 %s", s->mon, s->mday, WK[s->wday % 7]);
        gfx_text(fb, &font_s, 16, 30, b, 0);
    } else {
        gfx_text(fb, &font_s, 16, 30, s->page == 2 ? "正在同步时间" : "长按设置键配网", 0);
    }
    if (s->wifi_ok) icon_wifi(fb, 330, 26);
    icon_bat(fb, 350, 12, s->bat);

    // 时间
    if (s->time_ok) {
        int h = s->hh;
        if (s->h12) {
            gfx_text(fb, &font_s, 16, 64, h < 12 ? "上午" : "下午", 0);
            h = h % 12; if (h == 0) h = 12;
        }
        snprintf(b, sizeof b, "%02d:%02d", h, s->mm);
    } else snprintf(b, sizeof b, "--:--");
    gfx_text(fb, &font_time, 200, 152, b, 1);

    gfx_rect(fb, 16, 166, 368, 3, 1);
    gfx_rect(fb, 199, 180, 2, 110, 1);

    // 温度
    icon_thermo(fb, 18, 182);
    if (s->sensor_ok) snprintf(b, sizeof b, "%.1f", conv(s->t, s->unit_f)); else snprintf(b, sizeof b, "--.-");
    snprintf(m, sizeof m, "最高 %.1f°  最低 %.1f°", conv(s->tmax, s->unit_f), conv(s->tmin, s->unit_f));
    cell(fb, 20, 190, b, s->unit_f ? "°F" : "°C", s->sensor_ok ? m : "");

    // 湿度
    icon_drop(fb, 216, 182);
    if (s->sensor_ok) snprintf(b, sizeof b, "%.0f", s->rh); else snprintf(b, sizeof b, "--");
    snprintf(m, sizeof m, "最高 %.0f%%  最低 %.0f%%", s->hmax, s->hmin);
    cell(fb, 216, 386, b, "%RH", s->sensor_ok ? m : "");
}
