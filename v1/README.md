# eink-thermo-clock — 知时 温湿度时钟

位置：只在服务器（`C:\Users\myl\Claude_Work\projects\eink-thermo-clock`），效果图在工作站同路径有副本。开始 2026-11-21。

## 已定方案（用户 2026-11-21 确认）
- 4.2″ 黑白墨水屏 GDEY042T81（SSD1683，400×300），ESP32-C3-MINI-1 WiFi 每天 03:00 NTP 对时
- SHT40 温湿度；Type-C 充电（TP4054 300mA）+ 603562 锂电（约 1300 mAh，目标待机 1 年）
- 整机 95 × 83 × 13 mm（比效果图高 2 mm，留给屏 FPC 在底部绕到 PCB 背面）
- 名字「知时 ZHISHI」Logo A；背面实心翻板支架；两键（设置/切换）在顶面；Type-C 在左侧；温湿度都带今日最高/最低
- 下单：方案 C，PCB 10 片只贴 5 片；过孔 0.3/0.5（嘉立创/华秋便宜档）；外壳公司拓竹 X2D 打 PLA
- 预算目标 ≤500 元（方案 C 估算约 626 元，等真实报价）

## 目录
| 路径 | 内容 |
|---|---|
| `hw/design.py` | **电路唯一数据源**：器件、网表、板上位置 |
| `hw/gen_sch.py` | 生成原理图 `thermo_clock.kicad_sch`（按功能块手工坐标布局并画导线，跨块信号用标签；自带短路/错连检查）；`check_net.py` 按引脚分组核对网表 |
| `hw/gen_pcb.py` | 生成 PCB（`place` 布局+导出 DSN，`finish` 导入布线+铺铜+缝合孔） |
| `hw/route.py` | Freerouting 自动布线（工具在 `Claude_Work/tools/freerouting`） |
| `hw/fab.py` | 导出 Gerber/钻孔 zip、BOM、CPL 到 `out/fab/` |
| `hw/lib/` | 立创封装/符号/3D（easyeda2kicad）+ 自建电池焊盘 |
| `mech/gen_case.py` | CadQuery 外壳：前壳、后盖、翻板 → `mech/out/*.step/stl`；`render.py` 出图 |
| `fw/` | ESP-IDF 5.5 固件；`tools/gen_fonts.py` 生成字库，`tools/preview.py` 预览屏幕 |
| `out/` | 效果图、原理图 PDF、BOM 核算、生产文件 |
| `in/datasheets/` | 屏规格书（模组 91×77×1.2，VA 85.8×64.5，参考电路第 31 页） |

## 重跑
```
cd hw
python -X utf8 gen_sch.py      # 再用 kicad-cli 导网表，python -X utf8 check_net.py out_net.net
"C:/Users/myl/AppData/Local/Programs/KiCad/10.0/bin/python.exe" gen_pcb.py place
python -X utf8 route.py
"C:/Users/myl/AppData/Local/Programs/KiCad/10.0/bin/python.exe" gen_pcb.py finish
python -X utf8 fab.py
cd ../mech && python -X utf8 gen_case.py
```

## 关键设计决定
- 屏 FPC 触点：规格书侧视图 + 微雪实物照片都确认朝屏正面；为保险选**上下双面触点** FPC 座 XUNPU FPC-05FB-24PH20（C2856831），方向判断错也能接通。
- 深睡计时用板载 32.768k 晶振（Arduino 版 ESP32 无法启用外部晶振，所以固件用 ESP-IDF）。
- 墨水屏局刷要上一帧图像：固件把上一帧的“显示状态”存 RTC 内存再重画，不占 15KB。
- 按键在 GPIO3/5（深睡可唤醒）；IO9(BOOT) 兼作屏 DC；救砖：TP2 接地 + TP1(EN) 拉低复位。

## 状态（2026-11-22）
- 原理图连线版（A3，ERC 0 错误、网表核对一致）→ `out/schematic.pdf`
- PCB 布线完成：DRC 0 未连线、0 间距错误；剩丝印提示 + J1 立创封装自带 GND 焊盘距定位孔 0.18mm（<0.2）
  - 屏去耦电容按排线座引脚顺序排，`gen_pcb.fanout()` 预布扇出线并锁定；隔热槽四周 0.45 禁布
  - 布线结果 `route/thermo_clock.ses`；`repair_slot.py` 是局部返修示例（拆线→补布）
- 下载接口 J3（1x3 2.54 交错孔 G/BOOT/EN，不贴件）；后盖翻板凹槽开槽+导向套。程序数据走 Type-C 原生 USB
- 生产文件 `out/fab/`：Gerber zip、BOM（25 种/每板 52 颗）、CPL；外壳干涉 0，工作站重新切片 61 min / 32.3 g（`bambu-print/out/1122_0007_zhishi_case_v1b`）
- 待办：嘉立创上传核价、DFM 看 LED1/二极管/Type-C 极性和旋转；买屏 5 片、603562 电池、Φ10×1.5 磁铁、泡棉胶
