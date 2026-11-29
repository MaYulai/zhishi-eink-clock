// GDEY042T81（SSD1683）驱动。命令序列参考 Good Display 规格书与 GxEPD2_420_GDEY042T81。
// 等待 BUSY 时 CPU 进入浅睡（约 0.13 mA），不空转。
#include "epd.h"
#include "board.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_sleep.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "epd";
static spi_device_handle_t s_spi;

#define BYTES (EPD_W / 8 * EPD_H)

static void cmd(uint8_t c)
{
    gpio_set_level(PIN_EPD_DC, 0);
    spi_transaction_t t = {.length = 8, .tx_buffer = &c};
    spi_device_polling_transmit(s_spi, &t);
    gpio_set_level(PIN_EPD_DC, 1);
}

static void data(const uint8_t *d, int n)
{
    gpio_set_level(PIN_EPD_DC, 1);
    while (n > 0) {
        int k = n > 4092 ? 4092 : n;
        spi_transaction_t t = {.length = k * 8, .tx_buffer = d};
        spi_device_polling_transmit(s_spi, &t);
        d += k; n -= k;
    }
}

static void data1(uint8_t v) { data(&v, 1); }

static void wait_busy(int timeout_ms)
{
    int64_t left = (int64_t)timeout_ms * 1000;
    while (gpio_get_level(PIN_EPD_BUSY) && left > 0) {
        gpio_wakeup_enable(PIN_EPD_BUSY, GPIO_INTR_LOW_LEVEL);
        esp_sleep_enable_gpio_wakeup();
        esp_sleep_enable_timer_wakeup(left);
        int64_t t0 = esp_timer_get_time();
        esp_light_sleep_start();
        left -= esp_timer_get_time() - t0;
    }
    gpio_wakeup_disable(PIN_EPD_BUSY);
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_GPIO);
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_TIMER);
    if (left <= 0) ESP_LOGW(TAG, "BUSY 超时");
}

void epd_init_bus(void)
{
    gpio_config_t o = {.pin_bit_mask = (1ULL << PIN_EPD_DC) | (1ULL << PIN_EPD_RST), .mode = GPIO_MODE_OUTPUT};
    gpio_config(&o);
    gpio_config_t i = {.pin_bit_mask = 1ULL << PIN_EPD_BUSY, .mode = GPIO_MODE_INPUT};
    gpio_config(&i);
    gpio_set_level(PIN_EPD_DC, 1);
    gpio_set_level(PIN_EPD_RST, 1);
    spi_bus_config_t bus = {.mosi_io_num = PIN_EPD_MOSI, .miso_io_num = -1, .sclk_io_num = PIN_EPD_SCK,
                            .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = 4096};
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
    spi_device_interface_config_t dev = {.clock_speed_hz = 10 * 1000 * 1000, .mode = 0,
                                         .spics_io_num = PIN_EPD_CS, .queue_size = 2};
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &s_spi));
}

static void hw_init(void)
{
    gpio_set_level(PIN_EPD_RST, 0); vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level(PIN_EPD_RST, 1); vTaskDelay(pdMS_TO_TICKS(10));
    wait_busy(200);
    cmd(0x12); wait_busy(200);                  // 软复位
    cmd(0x21); data1(0x40); data1(0x00);        // 红色 RAM 旁路
    cmd(0x3C); data1(0x05);                     // 边框
    cmd(0x11); data1(0x03);                     // X+、Y+
    cmd(0x44); data1(0x00); data1((EPD_W - 1) / 8);
    cmd(0x45); data1(0x00); data1(0x00); data1((EPD_H - 1) & 0xFF); data1((EPD_H - 1) >> 8);
}

static void write_ram(uint8_t reg, const uint8_t *img)
{
    cmd(0x4E); data1(0x00);
    cmd(0x4F); data1(0x00); data1(0x00);
    cmd(reg); data(img, BYTES);
}

void epd_full(const uint8_t *img)
{
    hw_init();
    write_ram(0x24, img);
    write_ram(0x26, img);
    cmd(0x22); data1(0xF7);       // 上电 + 读温度 + 全刷波形 + 下电
    cmd(0x20); wait_busy(6000);
}

void epd_partial(const uint8_t *old_img, const uint8_t *new_img)
{
    hw_init();
    cmd(0x3C); data1(0x80);       // 局刷时边框保持
    write_ram(0x26, old_img);
    write_ram(0x24, new_img);
    cmd(0x21); data1(0x00); data1(0x00);
    cmd(0x22); data1(0xFF);       // 上电 + 局刷波形(mode2) + 下电
    cmd(0x20); wait_busy(3000);
}

void epd_sleep(void)
{
    cmd(0x10); data1(0x01);       // 深睡 mode1，RAM 保持
}
