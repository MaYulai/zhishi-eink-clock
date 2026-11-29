// GDEY042T81（SSD1683）4.2 寸墨水屏驱动
#pragma once
#include <stdint.h>
#include <stdbool.h>

void epd_init_bus(void);
// 全刷：old/new 两块 RAM 都写成 img，刷新约 2~3 s
void epd_full(const uint8_t *img);
// 局刷：old 写上一帧，new 写本帧，刷新约 0.4 s
void epd_partial(const uint8_t *old_img, const uint8_t *new_img);
// 关模拟电路并进入深睡（RAM 保持）
void epd_sleep(void);
