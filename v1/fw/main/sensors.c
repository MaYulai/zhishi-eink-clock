#include "sensors.h"
#include "board.h"
#include "driver/i2c_master.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static uint8_t crc8(const uint8_t *d)
{
    uint8_t c = 0xFF;
    for (int i = 0; i < 2; i++) {
        c ^= d[i];
        for (int b = 0; b < 8; b++) c = (c & 0x80) ? (c << 1) ^ 0x31 : c << 1;
    }
    return c;
}

bool sht40_read(float *t_c, float *rh)
{
    i2c_master_bus_config_t bc = {.i2c_port = 0, .sda_io_num = PIN_I2C_SDA, .scl_io_num = PIN_I2C_SCL,
                                  .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
                                  .flags.enable_internal_pullup = false};
    i2c_master_bus_handle_t bus;
    if (i2c_new_master_bus(&bc, &bus) != ESP_OK) return false;
    i2c_device_config_t dc = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = 0x44, .scl_speed_hz = 100000};
    i2c_master_dev_handle_t dev;
    bool ok = false;
    if (i2c_master_bus_add_device(bus, &dc, &dev) == ESP_OK) {
        uint8_t c = 0xFD, r[6];
        if (i2c_master_transmit(dev, &c, 1, 50) == ESP_OK) {
            vTaskDelay(pdMS_TO_TICKS(10));
            if (i2c_master_receive(dev, r, 6, 50) == ESP_OK && crc8(r) == r[2] && crc8(r + 3) == r[5]) {
                uint16_t st = (r[0] << 8) | r[1], srh = (r[3] << 8) | r[4];
                *t_c = -45.0f + 175.0f * st / 65535.0f;
                float h = -6.0f + 125.0f * srh / 65535.0f;
                *rh = h < 0 ? 0 : (h > 100 ? 100 : h);
                ok = true;
            }
        }
        i2c_master_bus_rm_device(dev);
    }
    i2c_del_master_bus(bus);
    return ok;
}

float vbat_read(void)
{
    adc_oneshot_unit_handle_t adc;
    adc_oneshot_unit_init_cfg_t uc = {.unit_id = ADC_UNIT_1};
    if (adc_oneshot_new_unit(&uc, &adc) != ESP_OK) return 0;
    adc_oneshot_chan_cfg_t cc = {.atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT};
    adc_oneshot_config_channel(adc, ADC_CHANNEL_4, &cc);
    adc_cali_handle_t cali = NULL;
    adc_cali_curve_fitting_config_t cf = {.unit_id = ADC_UNIT_1, .chan = ADC_CHANNEL_4, .atten = ADC_ATTEN_DB_12,
                                          .bitwidth = ADC_BITWIDTH_DEFAULT};
    adc_cali_create_scheme_curve_fitting(&cf, &cali);
    int sum = 0, mv = 0, raw;
    for (int i = 0; i < 8; i++) {
        adc_oneshot_read(adc, ADC_CHANNEL_4, &raw);
        if (cali && adc_cali_raw_to_voltage(cali, raw, &mv) == ESP_OK) sum += mv;
        else sum += raw * 3100 / 4095;
    }
    if (cali) adc_cali_delete_scheme_curve_fitting(cali);
    adc_oneshot_del_unit(adc);
    return sum / 8 / 1000.0f * VBAT_DIVIDER;
}

int vbat_level(float v)
{
    if (v >= 3.95f) return 4;
    if (v >= 3.80f) return 3;
    if (v >= 3.65f) return 2;
    if (v >= 3.50f) return 1;
    return 0;
}
