#pragma once
#include <stdbool.h>

bool net_has_creds(void);
// 连 WiFi + SNTP 对时，超时返回 false。成功后系统时间已更新（时区 CST-8）
bool net_sync_time(int timeout_s);
// 开热点配网，阻塞直到保存成功（重启）或超时（返回）
void net_provision(const char *ap_name, int timeout_s);
void net_ap_name(char *out, int n);
