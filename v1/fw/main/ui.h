#pragma once
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    bool time_ok;              // 时间是否有效（对过时）
    uint8_t hh, mm, mon, mday, wday;
    float t, rh;               // 当前温湿度（摄氏）
    float tmin, tmax, hmin, hmax;
    bool sensor_ok;
    bool unit_f;               // 华氏显示
    bool h12;                  // 12 小时制
    bool wifi_ok;              // 最近 26 小时内对时成功
    uint8_t bat;               // 0~4 格
    uint8_t page;              // 0 正常；1 配网提示；2 正在对时
    char ap_name[24];
} ui_state_t;

void ui_draw(uint8_t *fb, const ui_state_t *s);
