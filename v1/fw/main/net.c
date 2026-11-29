// WiFi：STA 对时（SNTP）+ SoftAP 网页配网。凭据存 NVS 命名空间 "wifi"。
#include "net.h"
#include <string.h>
#include <stdlib.h>
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "esp_http_server.h"
#include "esp_mac.h"
#include "esp_log.h"
#include "esp_system.h"
#include "nvs.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"

static const char *TAG = "net";
static EventGroupHandle_t s_ev;
#define GOT_IP BIT0

static bool load(char *ssid, char *pass)
{
    nvs_handle_t h;
    if (nvs_open("wifi", NVS_READONLY, &h) != ESP_OK) return false;
    size_t a = 33, b = 65;
    bool ok = nvs_get_str(h, "ssid", ssid, &a) == ESP_OK && nvs_get_str(h, "pass", pass, &b) == ESP_OK && ssid[0];
    nvs_close(h);
    return ok;
}

bool net_has_creds(void)
{
    char s[33], p[65];
    return load(s, p);
}

void net_ap_name(char *out, int n)
{
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_WIFI_SOFTAP);
    snprintf(out, n, "ZhiShi-%02X%02X", mac[4], mac[5]);
}

static void on_ev(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) xEventGroupSetBits(s_ev, GOT_IP);
    else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) esp_wifi_connect();
}

static void common_init(void)
{
    static bool done;
    if (done) return;
    done = true;
    esp_netif_init();
    esp_event_loop_create_default();
    s_ev = xEventGroupCreate();
}

bool net_sync_time(int timeout_s)
{
    char ssid[33], pass[65];
    if (!load(ssid, pass)) return false;
    common_init();
    esp_netif_t *sta = esp_netif_create_default_wifi_sta();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    esp_event_handler_instance_t h1, h2;
    esp_event_handler_instance_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_ev, NULL, &h1);
    esp_event_handler_instance_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_ev, NULL, &h2);
    wifi_config_t wc = {0};
    strncpy((char *)wc.sta.ssid, ssid, sizeof wc.sta.ssid);
    strncpy((char *)wc.sta.password, pass, sizeof wc.sta.password);
    esp_wifi_set_mode(WIFI_MODE_STA);
    esp_wifi_set_config(WIFI_IF_STA, &wc);
    esp_wifi_start();
    esp_wifi_connect();
    bool ok = false;
    if (xEventGroupWaitBits(s_ev, GOT_IP, pdTRUE, pdTRUE, pdMS_TO_TICKS(timeout_s * 1000)) & GOT_IP) {
        esp_sntp_config_t sc = ESP_NETIF_SNTP_DEFAULT_CONFIG_MULTIPLE(2, ESP_SNTP_SERVER_LIST("ntp.aliyun.com", "cn.pool.ntp.org"));
        esp_netif_sntp_init(&sc);
        ok = esp_netif_sntp_sync_wait(pdMS_TO_TICKS(10000)) == ESP_OK;
        esp_netif_sntp_deinit();
    }
    ESP_LOGI(TAG, "对时 %s", ok ? "成功" : "失败");
    esp_event_handler_instance_unregister(IP_EVENT, IP_EVENT_STA_GOT_IP, h1);
    esp_event_handler_instance_unregister(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, h2);
    esp_wifi_disconnect();
    esp_wifi_stop();
    esp_wifi_deinit();
    esp_netif_destroy_default_wifi(sta);
    return ok;
}

// ---------------- 配网网页 ----------------
static const char PAGE[] =
    "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
    "<title>知时 配网</title><style>body{font-family:sans-serif;max-width:360px;margin:40px auto;padding:0 16px}"
    "input{width:100%;padding:10px;margin:6px 0 14px;font-size:16px;box-sizing:border-box}"
    "button{width:100%;padding:12px;font-size:16px}</style></head><body><h2>知时 温湿度时钟</h2>"
    "<p>填写家里的 2.4G WiFi，用于每天自动对时。</p><form method='post' action='/save'>"
    "WiFi 名称<input name='s' maxlength='32'>密码<input name='p' type='password' maxlength='64'>"
    "<button>保存并重启</button></form></body></html>";

static void url_decode(char *s)
{
    char *o = s;
    for (; *s; s++) {
        if (*s == '+') *o++ = ' ';
        else if (*s == '%' && s[1] && s[2]) { char h[3] = {s[1], s[2], 0}; *o++ = (char)strtol(h, 0, 16); s += 2; }
        else *o++ = *s;
    }
    *o = 0;
}

static void field(const char *body, const char *key, char *out, int n)
{
    out[0] = 0;
    char k[4]; snprintf(k, sizeof k, "%s=", key);
    const char *p = body;
    while ((p = strstr(p, k))) {
        if (p == body || p[-1] == '&') {
            p += strlen(k);
            int i = 0;
            while (*p && *p != '&' && i < n - 1) out[i++] = *p++;
            out[i] = 0; url_decode(out); return;
        }
        p++;
    }
}

static volatile bool s_saved;

static esp_err_t h_root(httpd_req_t *r)
{
    httpd_resp_set_type(r, "text/html; charset=utf-8");
    return httpd_resp_send(r, PAGE, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t h_save(httpd_req_t *r)
{
    char body[256] = {0}, ssid[33], pass[65];
    int n = httpd_req_recv(r, body, sizeof body - 1);
    if (n <= 0) return ESP_FAIL;
    field(body, "s", ssid, sizeof ssid);
    field(body, "p", pass, sizeof pass);
    nvs_handle_t h;
    if (ssid[0] && nvs_open("wifi", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_str(h, "ssid", ssid); nvs_set_str(h, "pass", pass); nvs_commit(h); nvs_close(h);
        s_saved = true;
    }
    httpd_resp_set_type(r, "text/html; charset=utf-8");
    return httpd_resp_sendstr(r, s_saved ? "<meta charset='utf-8'><h3>已保存，设备重启后自动对时。</h3>"
                                         : "<meta charset='utf-8'><h3>WiFi 名称不能为空</h3>");
}

void net_provision(const char *ap_name, int timeout_s)
{
    common_init();
    esp_netif_t *ap = esp_netif_create_default_wifi_ap();
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    esp_wifi_init(&cfg);
    wifi_config_t wc = {0};
    strncpy((char *)wc.ap.ssid, ap_name, sizeof wc.ap.ssid);
    wc.ap.ssid_len = strlen(ap_name);
    wc.ap.max_connection = 2;
    wc.ap.authmode = WIFI_AUTH_OPEN;
    wc.ap.channel = 6;
    esp_wifi_set_mode(WIFI_MODE_AP);
    esp_wifi_set_config(WIFI_IF_AP, &wc);
    esp_wifi_start();
    httpd_handle_t srv = NULL;
    httpd_config_t hc = HTTPD_DEFAULT_CONFIG();
    if (httpd_start(&srv, &hc) == ESP_OK) {
        httpd_uri_t u1 = {.uri = "/", .method = HTTP_GET, .handler = h_root};
        httpd_uri_t u2 = {.uri = "/save", .method = HTTP_POST, .handler = h_save};
        httpd_register_uri_handler(srv, &u1);
        httpd_register_uri_handler(srv, &u2);
    }
    for (int i = 0; i < timeout_s * 10 && !s_saved; i++) vTaskDelay(pdMS_TO_TICKS(100));
    if (s_saved) { vTaskDelay(pdMS_TO_TICKS(1500)); esp_restart(); }
    if (srv) httpd_stop(srv);
    esp_wifi_stop();
    esp_wifi_deinit();
    esp_netif_destroy_default_wifi(ap);
}
