// 知时 温湿度时钟 V1.0 —— 引脚定义（与 hw/design.py 一致）
#pragma once

#define PIN_EPD_SCK   6
#define PIN_EPD_MOSI  7
#define PIN_EPD_CS    10
#define PIN_EPD_DC    9     // 同时是 BOOT 引脚，板上 10k 上拉
#define PIN_EPD_RST   21    // U0TXD，上电时 ROM 日志会抖动它，只会复位屏，无害
#define PIN_EPD_BUSY  20    // U0RXD，高电平=忙

#define PIN_I2C_SDA   8
#define PIN_I2C_SCL   2

#define PIN_KEY_SET   3     // 设置键，低有效，可唤醒深睡
#define PIN_KEY_MODE  5     // 切换键，低有效，可唤醒深睡

#define PIN_VBAT_ADC  4     // ADC1_CH4，VBAT 经 1M/1M 分压
#define VBAT_DIVIDER  2.0f

#define EPD_W 400
#define EPD_H 300
