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


## V2 音频版（2026-11-22 开始，用户确认）
- V1（无音频、ESP32-C3）完整封存在 `v1/`（工作站 `out` 也复制到 `v1_out`），勿删勿改
- 主控换 ESP32-S3-WROOM-1-N16R8（C2913202）；PDM 麦克风 MSM261DGT003（C48227730，IO38 供电）；
  功放 MAX98357A（C910544，SD=IO7）；喇叭 GSPK3020035PN-8R1.0W-L100（C530556，30×20×3.5，引线焊 LS1）
- 唤醒：插 USB 时唤醒词「Hi 小知」（MultiNet 自定义命令词 "hai xiao zhi"）；电池时按「说话」键（新增 SW3）
- 对话：云端大模型，固件基于 xiaozhi-esp32（`fw2/xiaozhi`，commit 92d400d，需 ESP-IDF 6.1）
  - 板级 `main/boards/zhishi-s3-eink/`：墨水屏 LVGL 显示类、PDM+I2S 音频、电源策略
  - `zs_clock.c` 沿用 V1 时钟逻辑：电池时每分钟快速路径刷新（不启动小智），空闲 15 秒深睡
  - `main.cc` 开头加了 `zs_clock_fast_path()`；CMakeLists/Kconfig 注册了板型
- 外壳：顶部三键（X25.5/17.5/9.5）、后盖喇叭定位筋+出声孔、右侧壁麦克风孔 Φ1.2；干涉 0
- 原理图 V2：网表核对一致（50 网络）
- 固件 V2 已编译通过（2026-11-21，ESP-IDF 6.1）：`powershell -NoProfile -ExecutionPolicy Bypass -File fw2uild.ps1`，日志 `fw2/build.log`
  - 产物 `fw2/out/`：`zhishi_v2_merged_0x0.bin`（整片，0x0 烧）、`xiaozhi.bin`、`generated_assets.bin`；对小智源码的全部改动 `zhishi_xiaozhi.patch`
  - 小智的 `scripts/build.py` 打了补丁：板型声明 `CONFIG_USE_CUSTOM_WAKE_WORD=y` 时不再强行换成「你好小智」；另选 MultiNet7 中文模型
  - 未上板验证
- PCB V2：用户定双层。升压电路（Q1/L1/D1–D3/C12/C14/R15/R16）整体移到 J2 右侧、J1 下方，让出 U1→J2/USB 总线走廊；
  4 层试布方案保留（`gen_pcb.py` 里 `LAYERS = 4` 即切回）。挪动前布局备份 `hw/route/design_before_boostmove.py`
  - 看板图：`dump_pcb.py`（KiCad python）→ `plot_pcb.py`（系统 python）
  - U1 引脚按走线方向重排（原理图/固件 config.h、zs_pins.h 已同步）：右列 IO8/18/17/7/6/5 = 屏 BUSY/RST/DC/CS/SCK/MOSI；
    上排 IO9=AMP_SD、IO10/11/12=I2S BCLK/LRCLK/DIN、IO13/14/21=KEY1/KEY2/KEY_TALK；TP3/TP4（TX/RX）移到 U1 左下
  - **布通**（2026-11-21）：DRC 0 未连线、0 电气错误（剩丝印提示 + J1 封装自带孔距 0.18）。最终布线 `route/2layer_final.ses`
    - Freerouting 写出的 SES 常比它日志说的少几段 → 用 `repair.py`（导回已有走线再补布）迭代 2～3 轮收敛
    - `gen_pcb.finish()` 里 `prune()` 反复清悬空线头/只连一层的过孔
  - 生产文件 `out/fab/ZhiShi_V2.0_*`（Gerber zip、BOM 27 种/每板 62 颗、CPL）；走线图 `out/PCB走线_V2_*.png`；原理图 `out/原理图_V2.0_连线版.pdf`
  - PCBA STEP 重出，外壳干涉 0；打印件 `mech/export_print.py` 重摆姿态（V1 打印件备份 `mech/out/print_v1/`）
  - 工作站切片 `bambu-print/out/1122_1219_zhishi_case_v2/zhishi_case_v2.gcode.3mf`：约 68 分钟 / 32.2 g（墙 5、填充 80%、树状支撑）
  - 3D 模型修正（2026-11-21）：立创模型 USB-C、K2-1114SA 按键、AWL3225 电感、SOD-123 二极管原点偏低（沉到板下），
    已在 `hw/lib/lcsc.pretty` 对应封装里加 model offset z（+1.5/+1.5/+0.55/+0.6）；重导 easyeda2kicad 会被覆盖，需重加。修正后重出 STEP，干涉仍 0
  - 交付包（工作站 `out/V2/`）：`ZhiShi_V2_KiCad/`（KiCad 10 工程，3D/库路径用 ${KIPRJMOD}，任意位置可打开）、
    `V2_结构件/`（前壳/后盖/翻板/外壳装配/PCBA/整机装配 STEP + 打印 STL）。整机装配由 `mech/export_assembly.py` 生成
  - 2026-11-21 晚修正：PCBA STEP 必须 `kicad-cli pcb export step --subst-models --user-origin=100x100mm`（板左上角为原点），
    否则 PCB 落在壳外、干涉检查空跑（interference.py 已加防呆断言）。真正查出后盖压 PCB 立柱撞 U5/C4/喇叭焊盘 →
    立柱改到 PCB x=5/24/50/82（y39.5），干涉 0；重新切片 `bambu-print/out/1122_1432_zhishi_case_v2b`（约 68 分钟 / 32.1 g）
  - V2 BOM 成本 `src/bom_cost_v2.py` → `out/bom_V2_20261121.csv`：板上 ¥84/板（扩展 10 种）、板外 ¥64/套、一次性约 ¥165；
    方案 C（PCB 10 贴 5、整机 5 套）约 ¥904，超原预算 500
  - 本地 DFM：线宽 0.25/0.3、间距 ≥0.15、过孔 0.3/0.5、Type-C 金属化槽 0.6、隔热槽 1.0 均满足嘉立创；位号字高 0.8（建议 ≥1.0）；
    极性核对 MBR0530 1=K、AO3400A G/S/D=1/2/3 与升压参考电路一致；装配图 `out/装配图_V2_元件面.pdf`
  - 11-23 屏 FPC 复核（佳显官网规格书与原版同为 Rev1.0，只多了参考电路元件要求表，本板 1µF/50V、4.7µF/25V、AO3400A、MBR0530 都满足）：
    FPC 根部宽 16mm 在 X39.3~55.3 处粘玻璃并在此向背面弯折，原前壳 (38,60) 托块正好堵住 → 托块改为 (4,14)(60,68)(70,90)，
    干涉检查加“屏FPC弯折区”；FPC 比需要长约 7mm，装配时在 PCB 背面成小拱。下一版 PCB 可把 J2 往板内移约 5mm 吃掉余量。
    重新切片 `bambu-print/out/1124_1250_zhishi_case_v2c`（约 68 分钟 / 32.0 g）
  - 全部拷到工作站 `out/V2/`（fab、fw、图、原理图、pcba.step）
  - 待办：V2 BOM 查价（`src/bom_cost.py` 还是 V1 价格）、嘉立创上传核价/DFM（重点看 U5 QFN、MK1 声孔朝向、二极管/LED/Type-C 极性旋转）；
    采购加喇叭 C530556；上板后验证固件（唤醒词、PDM 录音、功放、深睡电流）

## 状态（2026-11-22）
- **已下单**（11-22）：嘉立创 PCB+SMT 用 `*_不贴U1` 的 BOM/CPL；U1 模组淘宝 ¥13 自购（到货核丝印 N16R8）；屏/电池/喇叭/磁铁/胶淘宝 5 套。
  等到货 → 打印外壳 → 按 `out/上板调试清单_V2.md` 上板验证固件（固件目前只编译通过）
- 原理图连线版（A3，ERC 0 错误、网表核对一致）→ `out/schematic.pdf`
- PCB 布线完成：DRC 0 未连线、0 间距错误；剩丝印提示 + J1 立创封装自带 GND 焊盘距定位孔 0.18mm（<0.2）
  - 屏去耦电容按排线座引脚顺序排，`gen_pcb.fanout()` 预布扇出线并锁定；隔热槽四周 0.45 禁布
  - 布线结果 `route/thermo_clock.ses`；`repair_slot.py` 是局部返修示例（拆线→补布）
- 下载接口 J3（1x3 2.54 交错孔 G/BOOT/EN，不贴件）；后盖翻板凹槽开槽+导向套。程序数据走 Type-C 原生 USB
- 生产文件 `out/fab/`：Gerber zip、BOM（25 种/每板 52 颗）、CPL；外壳干涉 0，工作站重新切片 61 min / 32.3 g（`bambu-print/out/1122_0007_zhishi_case_v1b`）
- 待办：嘉立创上传核价、DFM 看 LED1/二极管/Type-C 极性和旋转；买屏 5 片、603562 电池、Φ10×1.5 磁铁、泡棉胶

## V2.1 PCB（2026-11-26，按用户 11 条规则重做，不投板）
- 目录 `hw_v21/`（`hw/` 是已下单的 V2.0，勿动）。网表、引脚、BOM 与 V2.0 完全相同，固件不用改。
- 重跑：`hw_v21/gen_pcb.py place` → `route.py` → `repair.py`+`route.py` 迭代（`route/loop.sh`）→ `gen_pcb.py finish` → `fab.py`（出到 `out/fab_v21`）；
  规则逐条核对 `check_rules.py` → `out/V2.1_规则核对.txt`。最终布线 `hw_v21/route/final_v21.ses`。
- 主要改动：U1 左移 8mm、天线两侧各 5mm 全层禁铜；J2 内收 5mm；三键间距 7 并右移（离电池框 2.65）；
  电源类 0.5mm（route.py CLASSES）+ DSN `snap_angle fortyfive_degree` + `pcb_post.chamfer` 45° 倒角；GND 缝合孔 4.2mm 网格全板（~280 个）；
  U1 EP 改 3.7 整块热焊盘 + 背面露铜 + 12 导热孔（乐鑫规格书图 11-1 位置），U1 GND 脚和 EP 用花焊盘便于手焊，模组底下补地孔（`hw_v21/lib/lcsc.pretty`）；ADC 分压贴 39 脚、背面 ADC_GUARD 只铺地；丝印自动摆放、压焊盘/出板的删掉。
- Freerouting 补不上的个别连接：`gen_pcb.fanout` 里锁定预布 J1 两个 VBUS 焊盘背面直连；`manual_fix` 用 `maze.py` 迷宫布线补 SPK_N/LED_A/VBAT→R5。
- DRC：0 未连线，只剩 J1 封装自带孔距 0.18（同 V2.0）。L1/D3/C12 位号放不下已隐藏（见装配图）。
- 配套外壳：`ZHISHI_PCB=V21 python gen_case.py`（输出 `mech/out_v21`，前壳按键开口 X22.5/15.5/8.5）；后盖改紧由 Codex 在笔记本做，不在本脚本里。
- 交付：笔记本 `out\V2.1\`。

## 前壳 v2e（2026-11-28）
- 问题：屏 91×77 必须从背面穿过 PCB 所在高度才能到前板；v2d 前壳的 4 根 PCB 侧定位筋（把通道收到 88.4 宽）和 3 个一体按键压柱（伸进腔内 2.5）挡住了屏，装不进去。
- 改法：删定位筋；压柱改 Φ2.0 深 1.0 盲孔，装好屏后从内侧插 1.75 耗材段（长 3.5、露 2.5）点胶，再装 PCB。PCB 靠屏背泡棉胶 + 后盖立柱固定，装 PCB 时插着 USB 线对位。
- 后盖、翻板不变（后盖收紧由 Codex 做）。备份 `mech/gen_case_v2d_backup.py`；笔记本 `mech/print_v2e_front/`（STL + 已切片 3mf）。

## 外壳 v2f（2026-11-28，取代 v2e，整套重打）
- 用户实测：屏 91×77 直角，四个角被内腔 R0.8 圆角顶住；上下余量小；屏 FPC 太长，PCB/屏下沿对齐时下方要 ≥6mm 折叠排线（原来只有 2.2）。
- 改动（gen_case.py 顶部 DY/XG 参数）：外形 95×83 → 95.4×87.5；屏/PCB 下方空间 6.5、上沿余量 0.4、两侧 0.4；内腔角 R0.5；
  左壁 Type-C/充电灯处内侧补 0.2 保持插头深度；底边卡扣 X40→12 让开 FPC 折叠区；翻板加长 4.3（铰轴随 J3 上移）。
- 后盖重做（用户说不用管 Codex 版）：单边间隙 0.15，卡扣凸点伸进槽 0.35（v2d 凸点离腔壁还差 0.05，等于没卡），带导入斜面。
- 按键：压柱改盲孔 Φ2.0 深 1.0，装好屏后从内侧插 1.75 耗材段长 3.7（露 2.7）点胶，再装 PCB。
- interference.py 新增"屏装入通道"（屏沿 Z 从背面推入的扫掠体）只查前壳，和 FPC 折叠区。全部 0 干涉。
- 笔记本 `mech/print_v2f/`：三件 STL + STEP + `zhishi_case_v2f.gcode.3mf`（一盘约 67 分钟、35g）。备份 gen_case_v2e_backup.py / gen_case_v2d_backup.py。
- 装配图/爆炸图/剖面图：`python -X utf8 mech/assembly_views.py` → `mech/out/views/`（6 张 PNG）；整机 STEP `mech/export_assembly.py`。笔记本副本 `mech/print_v2f/views/`。

## 外壳 v2g（2026-11-29，取代 v2f）
- 屏四周余量再加 0.2：两侧 0.6（外形 95.8 宽）、上沿 0.6（高 87.7）、下沿托块降 0.2（排线空间 6.3）。
- 后盖与前壳不留间隙（GAP=0，用户实测之前都偏松），卡扣凸点仍伸进槽 0.35。
- 按键恢复一体压柱。屏装法：上沿先进、斜 10~20° 绕过压柱，贴前板上滑到位再放平；interference.py“屏斜装路径”逐姿态验证 0 碰撞（30° 放平时会擦到）。
- 喇叭定位改跑道形圈（20.5×30.5 内腔、壁 1.0、高 2.5，下端开 5mm 引线口）。
- 笔记本 `mech/print_v2g/`：STL/STEP/`zhishi_case_v2g.gcode.3mf`（约 68 分钟、36g）+ `views/` 装配图。备份 gen_case_v2f_backup.py。

## 外壳 v2h（2026-11-29，取代 v2g；前壳只加了顶部限位挡块，后盖改动大）
- PCB 左右定位：后盖两侧长挡板（X≤3.3 / ≥91.7，夹 PCB 两边各 0.2，高到 Z9.6，离屏 0.7），让开 Type-C/充电灯、通风栅/麦克风。
- 防压碎屏：后盖 Z 向 5 个硬限位顶在前壳上（底部 3 根 Φ3 立柱顶底部托块下表面 Z9.0；顶部 2 个凸台顶前壳顶壁挡块下表面 Z6.6），
  压 PCB 的 4 根立柱改留 0.3 只作后备。验证：后盖前推 0.25 仍不碰 PCB/屏，0.6 才碰 PCB、不碰屏。
- 顺带修 v2g 遗留：Type-C 处内壁补厚与后盖加强沿重叠 0.1（补厚改从 Z4.1 起）。
- 笔记本 `mech/print_v2h/`（3mf 约 73 分钟、38g + views）。备份 gen_case_v2g_backup.py。

## 外壳 v2i（2026-11-29，取代 v2h，三个件都要重打）
用户反馈：支架短、支起来不方便；嵌入后壳太浅装不牢；喇叭槽要上下都能出线、最好夹住喇叭。
- **翻板加长到外框底面**：下沿 Y2.3 → 0.2，与外框底面齐平；前壳底壁对应处开避让口（比凹槽再深 0.8 当指甲槽）。
- **铰轴加深**：Z1.0 → 1.6，翻板整体下沉 0.6，后盖支架区加厚 3.1 → 3.7（凹槽底仍剩 0.75）；卡入开口 1.7 的导入段从约 0.3 长到约 0.9。
- **新增真正的限位**：仿真（`mech/flap_angle.py`，按铰轴转翻板查与后盖/前壳的干涉）发现 v2h 及以前**没有任何止挡**，
  翻板能转到约 115° 才碰到，角度全靠铰链摩擦。现在翻板铰轴上方加 2mm 楔形尾巴，打开到 35° 时斜面整面贴住凹槽底，整机后仰约 19°。
- **底边右侧卡扣 X65 → X73、半宽 5.2 → 4.0**：原位置的悬臂根部被翻板凹槽切掉 X59.8~67.8，只剩 2.4mm 宽的根连着。
- **喇叭圈**：上下两端都开 5mm 出线口；圈加高到喇叭顶面以上 0.6，两条直边内侧各 2 个卡爪（伸进 0.5、上沿 45° 导入），按进去卡住。
- 干涉检查 0 项（含屏斜装 51 个姿态）。打印：笔记本 `mech/print_v2i/`（STL/STEP/`zhishi_case_v2i.gcode.3mf` 约 74 分钟 38g、views/）。


## 外壳 v2j（2026-12-11，取代 v2i，三个件都要重打）
- **喇叭圈出线口** 5 → 7mm（上下两端）。
- **左右两侧各加 2 个卡扣**（Y47、Y73，半宽 5.2，截面和上下边一样：凸点进槽 0.35、槽深 0.5）。PCB 侧挡板相应改为只留 Y9~15 和 Y53.6~66.4 两段。
- **Type-C 开口底板** 0.6 → 1.2mm（向外加厚；外表面不变，沉台变浅 0.6，高 7.0 → 6.6；内侧补厚延伸到前板，整圈都是 1.2）。
  插座口在 X3.33，插头胶壳停在 X0.6，相距 2.7mm（v2i 为 2.1mm）→ 插头少插入 0.6mm，**打出来先试插**；不行改 `USB_FLOOR`。
- **翻板** 2.0 → 1.6mm；后盖支架区 3.7 → 4.2，凹槽底由 0.75 加到 1.8（本体段）/1.25（铰轴段）。
- **前壳底边避让** 深 3.75 → 2.4（=翻板内表面 Z2.2 + 0.2）；指甲槽改在翻板下沿中间（16 宽、深 0.8）。
- 检查：干涉 0 项，翻板限位仍约 35°。`interference.py`/`assembly_views.py` 的翻板改用内存模型（STEP 读回的翻板做布尔返回空）。
- 打印：笔记本 `mech/print_v2j/`。
