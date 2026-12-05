# STM32 GPS SHOW 系统说明

> 本文档记录系统运行流程、电源网络、各原理图页和元器件作用，便于后续查阅。
> 基于 2026-11-29 当前原理图整理；最近更新：GPS 定为 5V 供电（模块信号按 3.3V 电平处理）、VFD 接口/亮度确定。原理图改动后请同步更新。

## 一、系统是做什么的

这是一个用 STM32F103C8T6 做的便携式 GPS / 环境 / 姿态显示产品：

- 通过串口 GPS 模块获取位置、时间、日期；GPS 模块自带磁罗盘，罗盘走 I2C。
- 通过 SHT40 获取环境温度、湿度。
- 通过 MPU6050 获取设备姿态和加速度。
- 通过光敏电阻判断环境光，自动调节 TFT 和 VFD 的亮度（VFD 用 0xE4 调光命令；TFT 用 PA8/BLK，PWM 调光待实测）。
- TFT 作为主显示，显示位置、温湿度、姿态等信息。
- VFD 主要用于练习，显示 GPS 时间/日期，显示内容由红外遥控切换。
- 两个按键、红外接收、EEPROM（保存罗盘校准、最后位置、设置）。
- 两节 21700 电池（1S2P 并联，约 3.6V / 8~10Ah），可用 Type-C 5V 供电并同时充电。

## 二、系统运行流程

### 2.1 插上 Type-C 时

```
Type-C VBUS (5V)
  → F1 2A PTC
  → VIN
  → BQ24074 充电/电源路径芯片
       ├─ 给电池充电（约 0.9A）
       └─ VSYS 给系统供电
  → MT3608 升压到 5V
  → AMS1117 稳压到 3.3V
```

- 产品由 Type-C 供电，同时电池充电，不需要开关。
- 电池充满后，BQ24074 自动停止充电。
- 插着 Type-C 时，即使电池没电，系统也能工作（BQ24074 电源路径）。

### 2.2 拔掉 Type-C 时

```
电池 → 保护电路 → VSYS（BQ24074 内部 BATFET）
  → MT3608 升压到 5V
  → AMS1117 稳压到 3.3V
```

- 电池通过 BQ24074 的内部 BATFET 给系统供电，不需要切换开关。
- 5V、3.3V 仍然存在，MCU、GPS（5V）、TFT、VFD、传感器继续工作。

### 2.3 低温 / 异常时

- 电池附近的 10K NTC 接在 BQ24074 的 TS 脚上。
- 温度超出允许范围时，BQ24074 暂停充电，但 VSYS 仍然给系统供电。
- 所以“低温禁止充电”和“插 Type-C 产品能用”可以同时满足。

### 2.4 电池保护

- 电芯正极直接到 `BAT+`（P+）。
- 电芯负极是 `B−`，经过 DW01A + FS8205A 保护 MOS 后才到 `GND`（P−）。
- 过充、过放、过流、短路时，保护 MOS 会断开。
- 注意：`B−` 和 `GND` 不能短接，否则保护失效。

## 三、电源网络解释（聊天记录原文）

先给结论：图里跟“5V”有关的网络其实有 **4 个，不是同一个东西**：

```
USB-C VBUS → F1 → VIN → BQ24074 → VSYS → MT3608 → 5V → AMS1117 → 3V3
```

`3V3` 是逻辑电源；`GND / BAT+ / B−` 是电池和地；`SW_NODE / FB / VDD_DW / DRAIN` 是局部节点，不是电源轨。

### 电源网络总表

| 网络 | 是什么 | 电压/来源 | 主要去向 | 注意 |
|---|---|---|---|---|
| `VBUS` | Type-C 输入的 5V | 5V，**只有插 Type-C 时才有** | J1 的 VBUS 脚 → F1；D1/D2 状态 LED；R25（BQ24074 EN2 上拉） | 不是产品内部 5V；在保险丝前 |
| `VIN` | 充电器输入（保护后） | 5V，只有插 Type-C 时才有 | F1 后 → D5 TVS、C20/C21 → U3 BQ24074 的 IN | 和 VBUS 之间隔了 F1/TVS |
| `VSYS` | BQ24074 电源路径输出（系统预稳压） | 插 USB 时约 4.4V；只有电池时 3.0~4.2V | MT3608 的 IN/EN、L1、C40 | 不是稳定 5V，随电池电压变化 |
| `5V` | MT3608 升压输出 | 5.0~5.1V，**电池或 USB 都有** | VFD J9-2/J9-3、GPS U10-2/C50/C51、AMS1117 输入、R40 反馈 | 这是产品内部 5V 轨，和 VBUS 完全不同 |
| `3V3` | AMS1117 稳压输出 | 3.3V | MCU、MPU6050、SHT40、AT24C32、VS1838B、TFT、各上拉电阻 | 逻辑电源；由 5V 降压得到 |
| `GND` | 系统地 = 保护后的电池负极 P− | 0V 参考 | 所有 IC/连接器地、Q1 S2、BQ24074 VSS/EP、MT3608/AMS1117 GND | **不是 B−**，中间隔着保护 MOS |
| `BAT+` | 保护后的电池正极 P+ | 3.0~4.2V | J2-1、BQ24074 BAT、R30、C31、R32 | 电芯正极直通，保护在负极 |
| `B−` | 电芯负极（保护前） | 电池负极 | J2-2、Q1 S1、U4 VSS、C30 | **不要接 GND**，否则保护 MOS 被旁路 |
| `VDD_DW` | DW01A 供电节点 | BAT+ 经 R30 100Ω | U4 VDD、C30 | 局部节点，不是电源轨 |
| `DRAIN` | FS8205A 两个 MOS 的共漏节点 | 内部节点 | Q1-2 / Q1-5 | 不对外接负载，只在保护芯片内部 |
| `SW_NODE` | MT3608 开关节点 | 0~5V 高频方波 | L1-2、U5 SW、D4 阳极 | 噪声最大，PCB 走线要短粗，远离 FB |
| `FB` | MT3608 反馈 | 0.6V | U5 FB、R40/R41 分压 | 高阻敏感节点，远离 SW_NODE |
| `NTC_TS` | 充电 NTC 温度检测 | 模拟电压 | U3 TS、C24、J3 | 不是电源；10K NTC 到 GND |
| `CC1` / `CC2` | Type-C 配置通道 | — | J1 CC 脚，各 5.1K 到 GND | 不是电源；决定 Type-C 给 5V |
| `PGOOD` / `CHG` | 充电状态 | — | U3 PGOOD#/CHG#、LED | 开漏信号，不是电源 |
| `LED_A` / `CHG_LED` | 状态 LED 串联节点 | — | R42/D3、R26/D1 | 不是电源轨 |

### 关键区别

#### 1. `VBUS`、`VIN`、`VSYS`、`5V` 不是一回事

- `VBUS`：USB-C 插座进来的 5V，**拔掉 Type-C 就没了**。
- `VIN`：经过 F1 PTC 和 D5 TVS 之后的充电器输入，**也只有插 Type-C 时才有**。
- `VSYS`：BQ24074 的电源路径输出。插 USB 时约 4.4V，拔掉后就是电池电压 3.0~4.2V。它不是稳定 5V。
- `5V`：MT3608 从 VSYS 升压出来的稳定 5V，**插不插 Type-C 都有**（只要电池有电）。VFD、GPS 的 5V 和 AMS1117 的输入都来自这里。

所以“微空的 5V 哪里来”答案是：**电池 → BQ24074 的 VSYS → MT3608 升压 → 5V**，不是直接来自 USB。

#### 2. `3V3` 不是电池直接来的

`3V3` 是 AMS1117 从 `5V` 降下来的。这样即使电池掉到 3.0V，3.3V 逻辑电源仍然稳定；代价是 AMS1117 有压差损耗。

#### 3. `GND` 和 `B−` 必须分开

- `BAT+` 是电芯正极，直接到 P+。
- 电芯负极是 `B−`；`B−` 经过 Q1（FS8205A）才到 `GND`（P−）。
- 所以 `GND` 是“保护后的负极”，`B−` 是“电芯负极”。PCB 上把 `B−` 和 `GND` 短接，等于把保护 MOS 旁路，过放/过流保护就失效了。

#### 4. `VDD_DW` / `DRAIN` 是保护电路内部节点

- `VDD_DW`：DW01A 的供电，来自 BAT+ 经 R30，C30 去耦。它不是对外电源。
- `DRAIN`：FS8205A 两个 MOS 的共漏点，只在保护电路内部，不接任何负载。

#### 5. `SW_NODE` / `FB` 不是电源轨

- `SW_NODE` 是 MT3608 的开关节点，高频、大电流、噪声大；PCB 上要短、粗、远离反馈和敏感信号。
- `FB` 是 0.6V 反馈点，高阻；R40/R41 分压要靠近芯片，远离 SW_NODE。

#### 6. GPS 接 5V，信号按 3.3V 电平处理

GPS 直接接 `5V`（厂家建议 5V）；U10-2、C50、C51 都在 `5V/GND` 上，`GPS_VCC` 和 J5 选择电路已删除。按当前假设，微空模块板上自带 3.3V 稳压，TX/RX/SCL/SDA 都是 3.3V 电平，所以 UART 直连 PA2/PA3、罗盘直连 I2C1，不加电平转换。**这个假设待用户实测确认**：模块单独 5V 上电，量 TX/SCL/SDA 空闲电压，必须 ≤3.6V；若为 5V，PA2/PA3 不耐 5V，SHT40/AT24C32 也不耐 5V，必须加电平转换/分压。

其余的 `TFT_CS / TFT_SCK / VFD_RST / VFD_CS / VFD_CLK / VFD_DA / KEY1 / I2C_1_SCL` 这些都是信号网络，不是电源轨。

## 四、各原理图页和元器件作用

### 4.1 `STM32F103C8T6` 页

- 最小系统：MCU、8MHz 晶振 X1、32.768kHz 晶振 X2、复位电路（R1/C1/SW1）、BOOT0（R2 下拉，R3 可选上拉）、BOOT1/PB2（R7 下拉）。
- 3.3V 去耦：C6~C9（100nF）。
- SWD 调试口 H1：3V3、GND、SWCLK、SWDIO。
- U12 GPS 测试口：3 针（GND、PA3、PA2），与 GPS 页 U10 的 PA2/PA3 并联；不要同时接两个 GPS。
- U11 USART1 口：3 针（GND、PA10/RX、PA9/TX），PA9/PA10 已从 VFD 释放。
- 扩展口 H2（XY-PZ254V-11-06P）：1 5V、2 GND、3 3V3、4 PA6、5 PA12、6 PC13；5V 和 3V3 之间隔 GND 防插偏；5V 外接负载 ≤200mA 且无短路保护；PA6/PC13 不耐 5V。PA11 已作 USB_DET；PB8/PB9 已作开机键（PWR_HOLD/PWR_KEY）；PA15 已作 VFD_RST，PA9/PA10 已作 USART1。
- 调试：H1 为 4 针 SWD；PA15/PB3/PB4 是 JTAG 引脚，CubeMX 必须选 Serial Wire，不能选 JTAG。

### 4.2 `MPU6050` 页

- U2 MPU6050：3.3V 供电，I2C2（PB10/PB11），地址 0x68（AD0 经 R6 下拉）。
- 中断 `MPU_INT` 到 PB3。
- I2C 上拉 R4/R5：4.7K。
- CPOUT C10：2.2nF；REGOUT C12：100nF；VDD C11：100nF；VLOGIC C13：10nF。
- 片内温度传感器可通过 MPU6050 寄存器读取。
- I2C2 为 MPU6050 专用总线；当前决定不把 MPU6050 挪到 I2C1，避免姿态采样和 GPS 罗盘排线共用总线。

### 4.3 `Power-Input` 页

- J1 Type-C 16P：VBUS/GND/CC1/CC2；CC1/CC2 各 5.1K 下拉（R20/R21）。
- F1：2A PTC 保险丝；D5：SMF5.0CA 双向 5V TVS。
- U3 BQ24074：1S 充电 + 电源路径。
  - 输入限流约 1.4A（R22 = 1.1K）。
  - 充电电流约 0.9A（R23 = 1K）。
  - TMR 接 GND：关闭安全定时器（10Ah 电池组充满时间超过定时器上限）；靠 ITERM 终止、TS 温度、DW01A 过充保护。
  - ITERM 悬空：默认 10% 终止。
  - TS 接 J3 的 10K NTC，C24 去耦；不接 NTC 时充电可能暂停，临时可用 10K 固定电阻模拟 25°C。
  - CE# 接地：常开充电。
  - EN1 接地、EN2 上拉 VBUS：ILIM 模式。
- 状态 LED：D2 绿色 PGOOD，D1 红色 CHG，各串 1K（R27/R26）。
- 输入/输出电容：C20/C21、C22/C23。

### 4.4 `Battery` 页

- J2：电池 2 针接口（BAT+/B−）。
- U4 DW01A + Q1 FS8205A：1S 过充/过放/过流/短路保护。
  - R30 100Ω 给 DW01A VDD 供电，C30 100nF。
  - R31 1K 接 CSI。
  - Q1 S1 到 B−（OD 驱动的放电管），S2 到 GND（P−，OC 驱动的充电管），DRAIN 为内部共漏。2026-12-05 已修正（原来 S1/S2 接反，过放保护会失效）。
- J3：NTC 2 针接口，接 BQ24074 TS。
- R32/R33 100K 分压得到 `BAT_ADC`（PA1），C32 100nF 滤波。
- C31 10µF 跨 BAT+/GND。

### 4.5 `Power-Rails` 页

- U5 MT3608：把 VSYS 升压到 5V。
  - L1 22µH；D4 SS34；C40 输入 10µF；C41/C42 10µF + C43 100nF 输出。
  - R40 100K / R41 13.3K 反馈，输出约 5.1V。
  - EN 接 VSYS，常开。
- U6 AMS1117-3.3：把 5V 降到 3.3V。
  - C44 输入 10µF；C45 10µF + C46 100nF 输出。
- D3 + R42：3.3V 电源指示灯。
- 5V 给 VFD、GPS 和 AMS1117；VFD 最亮电流仍需实测。

- 开机键软开关（2026-12-05 新增，同在 Power-Rails 页左侧）：
  - Q2 AO3401A（P-MOS）：S=VSYS，D=`VSYS_SW`，G=`PWR_G`；R70 100K 把 `PWR_G` 上拉到 VSYS，默认关断。
  - Q3 2N7002：D=`PWR_G`，S=GND，G=`PWR_HOLD_G`；PB8 经 R71 1K 驱动；R72 100K + C70 1µF 到 GND（约 100ms 保持，复位/SWD 下载时不掉电）。
  - SW4 开机键：`PWR_BTN` 到 GND；D7 BAV70（共阴极开关二极管，低漏电；不用肖特基 BAT54C，避免车内高温漏电让 Q2 半导通）接 `PWR_BTN`，A1 接 `PWR_G`（按下开机），A2 接 PB9（MCU 读按键）；R73 10K 把 PB9 上拉到 3V3。
  - 流程：按住 SW4 → Q2 导通上电 → 固件立即拉高 PB8 自锁；长按或低电压 → 固件拉低 PB8，松手后断电。关机时插 Type-C 照常充电。
  - U5 IN/EN、L1-1、C40 已接 `VSYS_SW`（Q2 之后）；C22/C23 留在 VSYS。
  - 注意：只在 MT3608 EN 上加开关不行，升压芯片关断后 VSYS 仍会经 L1/D4 漏到 5V。
- USB 来电自动开机 + USB 检测（2026-12-05 新增，Power-Rails 页左下）：
  - Q4 2N7002：D=`PWR_G`，S=GND，G=`USB_ON`；R74 10K 从 VIN 到 `USB_ON`，R75 100K 从 `USB_ON` 到 GND。插 USB 即拉低 PWR_G 开机。
  - R76 10K / R77 20K 把 VIN 分压到约 3.3V，接 **PA11**（网络名 `PA11`，作 USB_DET；PA11 耐 5V）。
  - 开机源是“或”关系：开机键 SW4、PB8 自锁、USB 来电，任一有效即 Q2 导通。
- 开关机/充电场景（充电完全由 BQ24074 自主决定，与是否开机无关）：
  | 场景 | 系统 | 充电 |
  |---|---|---|
  | 关机时插 USB（车载） | 自动开机 | 电池不满就充，满了不充（约 4.1V 以下再自动复充） |
  | 按键开机后插 USB | 不断电继续运行 | 边充边用：USB 先供系统，余量给电池（输入限流约 1.4A） |
  | 插着 USB 长按关机 | 硬件关不掉（Q4 保持导通）；固件只关显示做“假关机” | 照常 |
  | USB 开机、未按过键，拔 USB（熄火） | 固件：等约 30s，存 EEPROM，拉低 PB8 关机 | 停止 |
  | 按键开机，拔 USB | 继续电池运行 | 停止 |
  | 未装电池，插 USB | 正常运行（BQ24074 电源路径，OUT 直接由 USB 供电） | 无（检测电池中，CHG 灯可能闪） |
  | 未装电池，拔 USB | 立即掉电，无保存时间 | — |
  | NTC 超温（车内低温/高温） | 正常运行 | 暂停 |
- 固件要求：USB_DET 有电时不做低压关机；无电池时 BAT_ADC 读数无意义（充电器检测电压会跳动），显示“无电池”；设置/最后位置要在变化时就写 EEPROM，不能只依赖关机前保存。


### 4.6 `GPS` 页

- U10：BX-SH1.0-6PWT 6 针 GPS 座。
  - 1 GND，2 5V，3 GPS_RX（模块 RX），4 GPS_TX（模块 TX），5 I2C_1_SCL（罗盘），6 I2C_1_SDA（罗盘）。
  - 7/8 固定脚接 GND。
- R8/R9：100Ω 串阻，PA2（MCU TX）→ R8 → U10-3（GPS RX）；PA3（MCU RX）← R9 ← U10-4（GPS TX）。
- 罗盘 SCL/SDA 走 I2C1（PB6/PB7），与 SHT40、AT24C32 共用总线；按模块信号为 3.3V 电平的假设，整条 I2C1 是 3.3V（待实测确认）。
- C50 10µF + C51 100nF 给 GPS 5V 去耦。
- 如果实测模块 TX/SCL/SDA 是 5V 电平：I2C1 罗盘段加 BSS138 双向电平转换，GPS_TX 到 PA3 加分压。

### 4.7 `Sensors` 页

- SHT40 改为外置模块（需外露测环境）：U13 B4B-XH-A-G 4 针座，1 3V3、2 GND、3 I2C_1_SDA、4 I2C_1_SCL（须与模块丝印一致）；地址 0x44；C52 100nF 留在座子旁去耦。原 U7 芯片已删除。
- R54/R55 是整条 I2C1 上拉（EEPROM、罗盘、SHT40 共用），不能删。
- R54/R55：I2C1 上拉 4.7K。
- RP1 GL5528 光敏电阻 + R56 10K 分压，输出 `LIGHT_ADC` 到 PA0；C53 100nF 滤波。

### 4.8 `User-IO` 页

- SW2/SW3：两个 4 针轻触按键，分别接 `KEY1`（PB4）、`KEY2`（PB5），R60/R61 10K 上拉，C60/C61 100nF 去抖。
- U8 VS1838B：38kHz 红外接收头，3.3V 供电，输出 `IR_OUT` 到 PB13；R62 10K 上拉，C62 100nF 去耦。
- U9 AT24C32：I2C1 EEPROM，地址 0x50；A0/A1/A2 接地，WP 接地（允许写），C63 100nF 去耦。保存罗盘校准、最后位置、设置。

### 4.9 `Display` 页

- LCD2 HS20S010B：2.0 英寸 240×320 ST7789 SPI TFT，3.3V 供电。
  - CLK→`TFT_SCK`（PA5），SDA→`TFT_MOSI`（PA7），RES→`TFT_RST`（PB1），DC→`TFT_DC`（PB0），CS1→`TFT_CS`（PA4），BLK→`TFT_BL`（PA8）。
  - BLK 是背光开关逻辑输入（默认亮，拉低灭），不是 LED 阳极；PA8 直连，无外部 MOS。PWM 调光是否支持手册未明确，待有 TFT 实物后实测；最坏只能开/关。
  - FCS 两个脚接 3V3（禁用板载字库），FSO 两个脚 NC。
  - C64 10µF + C65 100nF 给 3.3V 去耦。
- J9 VFD 7 针：1 GND，2 5V，3 EN，4 RST，5 CS，6 CLK，7 DA。
  - J9-3 EN 直接接 5V；`VFD_RST` 接 PA15，R10 10K 上拉到 3V3；`VFD_CS` 接 PB14，`VFD_CLK` 接 PB12，`VFD_DA` 接 PB15。
  - PA9/PA10 已释放给 USART1，接 U11 3 针座；不再是 VFD_EN/VFD_RST。
  - C66 10µF + C67 100nF 给 5V 去耦。
  - 实测：VCC 和 EN 都接 5V，3.3V GPIO 可直接驱动 RST/CS/CLK/DA，不需要电平转换。
  - 亮度：VFD 支持 0xE4 调光命令；实测只把 `VFD_BRIGHTNESS` 从 230 改到 100，显示变暗。5V 固定供电正确，不需要 PA15 PWM 调 VCC。
  - PA15 是 JTDI，固件必须 SWD-only；VFD 的 CS/CLK/DA 没有外部上拉，若上电乱码可给 CS 加 10K 上拉到 3V3。

## 五、MCU 引脚分配

| 引脚 | 网络 | 用途 |
|---|---|---|
| PA0 | `LIGHT_ADC` | 光敏 ADC |
| PA1 | `BAT_ADC` | 电池电压 ADC |
| PA2 | `PA2` / `GPS_RX` 经 R8 | USART2 TX → GPS RX；U12-3 |
| PA3 | `PA3` / `GPS_TX` 经 R9 | USART2 RX ← GPS TX；U12-2 |
| PA4 | `TFT_CS` | TFT 片选 |
| PA5 | `TFT_SCK` | TFT SPI 时钟 |
| PA6 | `PA6` | 扩展口 H2-4；可作 ADC_IN6 / SPI1_MISO / GPIO；不耐 5V |
| PA7 | `TFT_MOSI` | TFT SPI 数据 |
| PA8 | `TFT_BL` | TFT 背光控制（BLK 逻辑输入，PWM 待测） |
| PA9 | `PA9` / `USART1_TX` | USART1 TX → U11-3 |
| PA10 | `PA10` / `USART1_RX` | USART1 RX → U11-2 |
| PA11 | `PA11`（USB_DET） | USB 来电检测输入：VIN 经 R76/R77 分压，高=有 USB |
| PA12 | `PA12` | 扩展口 H2-5；GPIO，耐 5V |
| PA13 | `PA13` | SWDIO |
| PA14 | `PA14` | SWCLK |
| PA15 | `VFD_RST` | VFD 复位；R10 10K 上拉到 3V3；JTDI，固件必须 SWD-only |
| PB0 | `TFT_DC` | TFT 数据/命令 |
| PB1 | `TFT_RST` | TFT 复位 |
| PB2 | `PB2` | BOOT1，R7 10K 下拉 |
| PB3 | `MPU_INT` | MPU6050 中断（JTDO，固件要关 JTAG） |
| PB4 | `KEY1` | 按键 1（NJTRST，固件要关 JTAG） |
| PB5 | `KEY2` | 按键 2 |
| PB6/PB7 | `I2C_1_SCL/SDA` | SHT40、AT24C32、GPS 罗盘 |
| PB8 | `PB8`（PWR_HOLD） | 开机自锁输出：高=保持供电，低=断电；经 R71 1K 驱动 Q3 |
| PB9 | `PB9`（PWR_KEY） | 开机键检测输入：低=按下；R73 10K 上拉，经 D7 隔离 |
| PB10/PB11 | `I2C_2_SCL/SDA` | MPU6050 专用；当前不挪到 I2C1 |
| PB12 | `VFD_CLK` | VFD 时钟 |
| PB13 | `IR_OUT` | 红外接收 |
| PB14 | `VFD_CS` | VFD 片选 |
| PB15 | `VFD_DA` | VFD 数据 |
| PC13 | `PC13` | 扩展口 H2-6；低驱动（≤3mA）、不耐 5V |

> U11 = USART1 3 针（GND/PA10/PA9）；U12 = GPS 测试 3 针（GND/PA3/PA2），与 U10 并联。

## 六、I2C 总线与地址

| 总线 | 引脚 | 设备 | 地址 | 上拉 |
|---|---|---|---|---|
| I2C1 | PB6/PB7 | SHT40 | 0x44 | R54/R55 4.7K |
| I2C1 | PB6/PB7 | AT24C32 | 0x50 | 同上 |
| I2C1 | PB6/PB7 | GPS 罗盘 | 以模块为准 | 同上 |
| I2C2 | PB10/PB11 | MPU6050 | 0x68（AD0 下拉） | R4/R5 4.7K |

> I2C1 现在有 3 个设备（外置 SHT40 模块、AT24C32、GPS 罗盘），按模块信号 3.3V 电平的假设全部是 3.3V。如果再把 MPU6050 挪过来就是 4 个设备；当前决定不挪，MPU6050 保留 I2C2 专用，姿态采样不受 GPS 排线和慢速传感器影响。I2C1 跑 400kHz 且排线较长时，可把 4.7K 上拉降到 2.2K 左右。

## 七、关键参数与设计选择

- 电池：两节 21700，1S2P 并联，约 3.6V / 8~10Ah；可更换；配 1S 保护。
- 充电：BQ24074，输入限流约 1.4A，充电约 0.9A；Type-C 5V/2A 供电能力足够。
- 电源路径：BQ24074 的 VSYS 给系统，插拔 Type-C 无需开关。
- 5V：MT3608 升压，约 5.1V；给 VFD、GPS、AMS1117。
- 3.3V：AMS1117 稳压；给 MCU、MPU6050、SHT40、EEPROM、IR、TFT。
- 电量检测：BAT_ADC 由 R32/R33 100K 分压，PA1 采样。
- 环境光：GL5528 + R56 10K 分压，PA0 采样；固件据此调 TFT/VFD 亮度。
- EEPROM：AT24C32（4KB），保存罗盘校准、最后位置、设置。
- 红外：VS1838B，38kHz，NEC 等协议由固件解码；切换 VFD 显示内容。
- 按键：两个，功能由固件定义。
- VFD：EN 固定 5V；RST=PA15（R10 10K 上拉）；CS=PB14；CLK=PB12；DA=PB15；亮度用 0xE4 调光命令，5V 固定供电。
- TFT 背光：BLK=PA8，逻辑开关输入，直接 GPIO；PWM 调光待有实物后实测。
- 充电：BQ24074 TMR 接 GND（关闭安全定时器），ITERM 悬空（默认 10% 终止）。
- 串口：USART1 PA9/PA10 引到 U11；USART2 PA2/PA3 接 GPS/U12；USART3 PB10/PB11 被 I2C2 占用；UART4/5 在 C8T6/LQFP48 不可用。

## 八、已知注意点 / 待确认

1. **VFD 接口已定**：J9-3 EN 固定接 5V；`VFD_RST`=PA15（R10 10K 上拉）；`VFD_CS`=PB14；`VFD_CLK`=PB12；`VFD_DA`=PB15。PA9/PA10 已释放给 USART1，接 U11。
2. **VFD 亮度**：0xE4 调光命令有效；实测 `VFD_BRIGHTNESS` 230→100 变暗；5V 固定供电，不需要 PA15 PWM 调 VCC。
3. **VFD 逻辑电平**：3.3V GPIO 可直接驱动 RST/CS/CLK/DA，不需要电平转换；CS/CLK/DA 无外部上拉，若上电乱码可给 CS 加 10K 上拉到 3V3。
4. **PA15/PB3/PB4 是 JTAG 引脚**：PA15=VFD_RST、PB3=MPU_INT、PB4=KEY1；CubeMX 必须选 Serial Wire，不能选 JTAG。
5. **TFT BLK**：HS20S010B 的 BLK 是背光开关逻辑输入（默认亮、拉低灭），PA8 直连，无外部 MOS；PWM 调光待有实物后实测，最坏只能开/关。
6. **TFT FCS/FSO**：FCS 接 3V3 禁用板载字库，FSO 悬空；如果以后要用字库，FCS 改 GPIO、FSO 接 PA6/SPI MISO。
7. **GPS 接 5V**：U10-2、C50、C51 在 5V；按模块 TX/RX/SCL/SDA 为 3.3V 电平处理，直连不加电平转换。**待实测确认**，若为 5V 电平需加电平转换/分压。
8. **BQ24074**：TMR 接 GND，关闭安全定时器；ITERM 悬空，默认 10% 终止。J3 不接 NTC 时充电可能暂停，临时可用 10K 固定电阻模拟 25°C。
9. **MT3608 / VFD 5V 电流**：L1 为 CYN5040-22UH；VFD 最亮电流未实测，注意 5V 掉压/发热。AMS1117 的 SOT-223 耗散也要注意。
10. **H1 SWD 没有 NRST**：按当前决定保留；如果需要 connect-under-reset，再加。
11. **U12 与 U10 的 GPS 串口并联**：U12 是 3 针测试口（GND/PA3/PA2），不要同时接两个 GPS 或 USB-TTL。
12. **扩展口 H2**：PA6/PA12/PC13 + 5V/GND/3V3 已引到 6 针排针，MCU 无空闲悬空引脚。
13. **DRC 当前结果（2026-12-05）**：0 error，1 条 warning `ATTRMATCHCODE`（器件库属性/Value 名称不一致，非电气问题）。
14. **串口资源**：USART1=PA9/PA10（U11，空闲）；USART2=PA2/PA3（GPS/U12）；USART3=PB10/PB11 被 I2C2（MPU6050）占用；UART4/5 在 C8T6/LQFP48 不可用。当前决定 MPU6050 保留 I2C2 专用，不挪到 I2C1；如果一定要第三个串口，优先 PA11/PA12 USB CDC，或再把 MPU 挪到 I2C1（4 个设备，需评估总线/排线）。
15. **VFD 驱动代码注意**：旧代码 `VFD_CS=PA4`、`VFD_RST=PA3`、SPI1 与当前板子不一致，上板前要改；`Light_On/Off` 宏写反（0xE9 全灭、0xEA 全亮）；DA 要求 LSB first；复位释放后加 10ms 延时。

## 九、版本记录

- 2026-11-29：初版，整理系统流程、电源网络、各页元器件作用、引脚分配和已知注意点。
- 2026-11-29 更新：GPS 改 3.3V；VFD EN 固定 5V、RST 移到 PA15 并加 R10 10K；PA9/PA10 改 USART1（U11）；TFT BLK 直连 PA8；BQ24074 TMR 悬空；确认 MPU6050 保留 I2C2，不挪到 I2C1。
- 2026-12-05：GPS 定为 5V 供电，模块信号按 3.3V 电平处理（待实测）。
- 2026-12-05：Q1 S1/S2 修正；BQ24074 TMR 接 GND；新增开机键软开关（Q2/Q3/D6/SW4/R70~R73/C70，PB8/PB9）。
- 2026-12-05：新增 USB 来电自动开机（Q4/R74/R75）与 USB_DET（R76/R77→PA11）；补充开关机/充电/无电池场景。
- 2026-12-05：开机键隔离二极管 D6 BAT54C 改为 D7 BAV70（C181110）。
- 2026-12-05：SHT40 改外置模块（U13 XH 4P，删 U7）；新增扩展口 H2（5V/GND/3V3/PA6/PA12/PC13）；DRC 0 error。
