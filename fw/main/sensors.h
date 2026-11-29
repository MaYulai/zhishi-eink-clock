#pragma once
#include <stdbool.h>

bool sht40_read(float *t_c, float *rh);   // 高精度测量，约 9 ms
float vbat_read(void);                      // 电池电压 V
int vbat_level(float v);                    // 0~4 格
