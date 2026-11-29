// 知时 温湿度时钟 固件主流程
// 每分钟整点被 RTC 定时器唤醒：读 SHT40 → 局刷屏幕 → 深睡。整点小时全刷一次防残影。
// 每天 03:00 连 WiFi 用 SNTP 对时（RTC 慢时钟用板载 32.768k 晶振，日漂移约 2 秒）。
// 按键：设置键 短按=立即对时，长按 3 秒=配网；切换键 短按=℃/℉，长按 2 秒=12/24 小时制；
//       两键同时按住 2 秒=维护模式（不睡 2 分钟，USB 可直接烧录）。
#include <string.h>
#include <time.h>
#include <sys/time.h>
#include "board.h"
#include "epd.h"
#include "gfx.h"
#include "ui.h"
#include "net.h"
#include "sensors.h"
#include "driver/gpio.h"
#include "esp_sleep.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "main";
#define MAGIC 0x5A485331u
#define TIME_VALID 1735689600   // 2025-01-01

typedef struct {
    uint32_t magic;
    bool prev_valid;
    ui_state_t prev;
    int day_key;                 // 年*1000+年内第几天，用于 0 点清零最高最低
    float tmin, tmax, hmin, hmax;
    time_t last_sync, last_try;
    uint16_t partial_cnt;
} rtc_state_t;

RTC_DATA_ATTR static rtc_state_t S;
static uint8_t fb_new[EPD_W / 8 * EPD_H], fb_old[EPD_W / 8 * EPD_H];
static bool g_unit_f, g_h12;

static void settings_load(void)
{
    nvs_handle_t h;
    if (nvs_open("cfg", NVS_READONLY, &h) == ESP_OK) {
        uint8_t v;
        if (nvs_get_u8(h, "unit_f", &v) == ESP_OK) g_unit_f = v;
        if (nvs_get_u8(h, "h12", &v) == ESP_OK) g_h12 = v;
        nvs_close(h);
    }
}

static void settings_save(void)
{
    nvs_handle_t h;
    if (nvs_open("cfg", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_u8(h, "unit_f", g_unit_f); nvs_set_u8(h, "h12", g_h12); nvs_commit(h); nvs_close(h);
    }
}

static void keys_init(void)
{
    gpio_config_t c = {.pin_bit_mask = (1ULL << PIN_KEY_SET) | (1ULL << PIN_KEY_MODE), .mode = GPIO_MODE_INPUT};
    gpio_config(&c);   // 板上 100k 上拉
}

static bool down(int pin) { return gpio_get_level(pin) == 0; }

// 返回按住时长（ms），封顶 cap
static int hold_ms(int pin, int cap)
{
    int t = 0;
    while (down(pin) && t < cap) { vTaskDelay(pdMS_TO_TICKS(20)); t += 20; }
    return t;
}

static void wait_release(void)
{
    for (int i = 0; i < 250 && (down(PIN_KEY_SET) || down(PIN_KEY_MODE)); i++) vTaskDelay(pdMS_TO_TICKS(20));
}

static void show(const ui_state_t *cur, bool full)
{
    ui_draw(fb_new, cur);
    if (full || !S.prev_valid) {
        epd_full(fb_new);
        S.partial_cnt = 0;
    } else {
        ui_draw(fb_old, &S.prev);          // 由上一帧的状态重画旧图，省去 15KB 的 RTC 内存
        epd_partial(fb_old, fb_new);
        S.partial_cnt++;
    }
    epd_sleep();
    S.prev = *cur;
    S.prev_valid = true;
}

static void deep_sleep_to_next_minute(bool time_ok)
{
    struct timeval tv;
    gettimeofday(&tv, NULL);
    int64_t us = time_ok ? (int64_t)(60 - tv.tv_sec % 60) * 1000000 - tv.tv_usec + 80000 : 60 * 1000000LL;
    if (us < 1000000) us += 60 * 1000000LL;
    wait_release();
    esp_sleep_enable_timer_wakeup(us);
    esp_deep_sleep_enable_gpio_wakeup((1ULL << PIN_KEY_SET) | (1ULL << PIN_KEY_MODE), ESP_GPIO_WAKEUP_GPIO_LOW);
    ESP_LOGI(TAG, "睡 %lld ms", us / 1000);
    esp_deep_sleep_start();
}

void app_main(void)
{
    setenv("TZ", "CST-8", 1);
    tzset();
    if (nvs_flash_init() != ESP_OK) { nvs_flash_erase(); nvs_flash_init(); }
    settings_load();
    keys_init();
    epd_init_bus();

    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    if (S.magic != MAGIC || cause == ESP_SLEEP_WAKEUP_UNDEFINED) {
        memset(&S, 0, sizeof S);
        S.magic = MAGIC;
    }

    bool force_sync = false, force_full = false;
    char ap[24];
    net_ap_name(ap, sizeof ap);

    // ---------- 按键 ----------
    if (cause == ESP_SLEEP_WAKEUP_GPIO || down(PIN_KEY_SET) || down(PIN_KEY_MODE)) {
        vTaskDelay(pdMS_TO_TICKS(30));
        if (down(PIN_KEY_SET) && down(PIN_KEY_MODE)) {
            int t = 0;
            while (down(PIN_KEY_SET) && down(PIN_KEY_MODE) && t < 2000) { vTaskDelay(pdMS_TO_TICKS(20)); t += 20; }
            if (t >= 2000) {
                ESP_LOGI(TAG, "维护模式：2 分钟内不睡，可用 USB 烧录");
                vTaskDelay(pdMS_TO_TICKS(120000));
            }
        } else if (down(PIN_KEY_SET)) {
            if (hold_ms(PIN_KEY_SET, 3000) >= 3000) {
                ui_state_t p = {.page = 1, .bat = vbat_level(vbat_read())};
                strncpy(p.ap_name, ap, sizeof p.ap_name - 1);
                S.prev_valid = false;
                show(&p, true);
                net_provision(ap, 300);   // 保存成功会自动重启；超时则回到正常显示
                force_full = true;
            } else force_sync = true;
        } else if (down(PIN_KEY_MODE)) {
            if (hold_ms(PIN_KEY_MODE, 2000) >= 2000) g_h12 = !g_h12; else g_unit_f = !g_unit_f;
            settings_save();
        }
    }

    // ---------- 对时 ----------
    time_t now = time(NULL);
    struct tm lt;
    localtime_r(&now, &lt);
    bool time_ok = now > TIME_VALID;
    bool due = time_ok ? ((lt.tm_hour == 3 && lt.tm_min == 0) ||
                          (now - S.last_sync > 30 * 3600 && lt.tm_min == 30))
                       : (now - S.last_try >= 3600 || S.last_try == 0);
    if (net_has_creds() && (force_sync || due)) {
        S.last_try = time(NULL);
        if (net_sync_time(15)) { S.last_sync = time(NULL); force_full = true; }
        now = time(NULL);
        localtime_r(&now, &lt);
        time_ok = now > TIME_VALID;
    }

    // ---------- 采集 ----------
    ui_state_t cur = {0};
    cur.sensor_ok = sht40_read(&cur.t, &cur.rh);
    cur.bat = vbat_level(vbat_read());
    int key = (lt.tm_year + 1900) * 1000 + lt.tm_yday;
    if (cur.sensor_ok) {
        if (key != S.day_key || S.tmax == 0) {
            S.day_key = key;
            S.tmin = S.tmax = cur.t; S.hmin = S.hmax = cur.rh;
        }
        if (cur.t < S.tmin) S.tmin = cur.t;
        if (cur.t > S.tmax) S.tmax = cur.t;
        if (cur.rh < S.hmin) S.hmin = cur.rh;
        if (cur.rh > S.hmax) S.hmax = cur.rh;
    }
    cur.tmin = S.tmin; cur.tmax = S.tmax; cur.hmin = S.hmin; cur.hmax = S.hmax;
    cur.time_ok = time_ok;
    cur.hh = lt.tm_hour; cur.mm = lt.tm_min; cur.mon = lt.tm_mon + 1; cur.mday = lt.tm_mday; cur.wday = lt.tm_wday;
    cur.unit_f = g_unit_f; cur.h12 = g_h12;
    cur.wifi_ok = S.last_sync && now - S.last_sync < 26 * 3600;
    // 显示值按 0.1℃ / 1% 取整，避免无意义的局刷
    cur.t = (int)(cur.t * 10 + (cur.t >= 0 ? 0.5f : -0.5f)) / 10.0f;
    cur.rh = (int)(cur.rh + 0.5f);

    // ---------- 刷屏 ----------
    bool full = force_full || !S.prev_valid || (time_ok && lt.tm_min == 0) || S.partial_cnt >= 90;
    if (full || memcmp(&cur, &S.prev, sizeof cur) != 0) show(&cur, full);
    ESP_LOGI(TAG, "%02d:%02d T=%.1f RH=%.0f bat=%d full=%d", cur.hh, cur.mm, cur.t, cur.rh, cur.bat, full);

    deep_sleep_to_next_minute(time_ok);
}
