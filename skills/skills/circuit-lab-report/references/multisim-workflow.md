# Multisim 仿真工作流

## 工具链定位（已内置，无需外找）

`multisim-cli`（源自 GitHub 项目 `1naruto-1/multisim-cli`）**已随本 skill 打包在 `vendor/multisim-cli/`**，自包含、免 pip 安装。入口固定为：

```
<skill 目录>/vendor/multisim-cli/scripts/msim.py
```

下文所有 `msim` 都指 `python <skill 目录>/vendor/multisim-cli/scripts/msim.py`。**不要去 Temp 或其它路径找 msim.py，也不要从网上重新克隆**——skill 里那份就是完整版。

**任务开始前先跑 `python scripts/preflight.py` 门禁**（它内部就是调用内置 msim.py 的 `doctor`）。若报 STOP：

1. 多数依赖用 `python vendor/multisim-cli/scripts/msim.py setup --capture` 自动安装（装 uv、32 位 Python、pywin32、截图依赖、建元件库；只写数据目录，不动系统 Python）。
2. 装完再跑 `python vendor/multisim-cli/scripts/msim.py doctor` 复查，全部 `ok` 才能继续。
3. **NI Multisim 14.x 本体必须用户自行安装并授权**（Windows 独占商业软件，无法随 skill 分发）。没有它就不能真实仿真截图——此时必须如实告知用户，绝不能用画图伪造。
4. 网络受限时 PyPI 用镜像：`https://mirrors.aliyun.com/pypi/simple/`。

首次使用跑 `python vendor/multisim-cli/scripts/msim.py parts init`，会初始化约 233 个元件。若 `parts list` 查不到 `FGEN`、`POTENTIOMETER_VIRTUAL`、`OSCILLOSCOPE`，先做这一步。

## 常用命令

| 命令 | 作用 |
|---|---|
| `doctor` | 检查进程、COM、元件库状态 |
| `parts list [关键词]` | 查元件名 |
| `parts show <元件名>` | 查引脚定义 |
| `build spec.json --preview out.png` | 生成 .ms14 并出静态预览（仅用于检查布局） |
| `inspect x.ms14` | 查看元件坐标与连线 |
| `capture x.ms14 outdir` | 打开 Multisim 跑仿真，抓电路图与仪器窗口 |
| `sim x.ms14 --nets vin,vout --tran 60m,2u --csv dir` | 瞬态仿真导出 CSV（有时会被对话框卡住） |
| `spice file.cir --cmd "tran 2u 60m"` | SPICE 通道兜底，用于纯数值验证 |
| `decode/encode` | .ms14 ↔ XML，用于改游标、电位器百分比等隐藏字段 |

## spec JSON 写法

```json
{
  "netlist": "* 注释\nXFG1 vin 0 0 FGEN WAVE=SQUARE FREQ=200 AMPLITUDE=1 OFFSET=1 DUTY=30\nR1 vin vout 2.5k\nC1 vout 0 0.1u\nXSC1 vout vin 0 nc1 0 nc2 OSCILLOSCOPE\n",
  "output": "C:/work/lab3_step.ms14",
  "layout": {
    "XFG1": [110, 335], "R1": [330, 300], "C1": [540, 335, 90],
    "XSC1": [720, 160], "GND": [[110, 440], [540, 455], [790, 260]]
  },
  "instruments": {
    "XSC1": {"timebase": "500us", "a_scale": "1V", "b_scale": "1V", "trigger": "auto"}
  },
  "sim_time": "20ms",
  "colors": {"vout": "red", "vin": "blue"}
}
```

要点：

- **信号源用 `FGEN`（函数信号发生器），不要用理想 `PULSE` 电压源。** 指导书常要求看频率、幅值、占空比、偏置，FGEN 的截图里才有这些参数栏；理想源在图上只显示 netlist 文本。
- 方波参数换算：周期 = 1/f；高电平时间 `tp = 周期 × 占空比`；跳变幅度 = 2 × 幅值；`OFFSET` 是直流偏置。
  - 例：200 Hz、占空比 40% → 周期 5 ms，tp = 2 ms；幅值 3 V、偏置 1 V → 高 +4 V、低 −2 V。
- `layout` 里第三个数是旋转角度。信号源和示波器若被导线穿过符号，微调坐标（横纵各错开 20~30 px）。
- `colors` 指定通道颜色，A 通道通常接输出（红），B 通道接输入（蓝）。

## 截图前必做：处理启动对话框

Multisim 启动时会弹许可/试用对话框，挡住自动化导致 `capture` 超时。启动时**同时**跑：

```bash
python scripts/click_dialogs.py 300 --title Multisim &
python vendor/multisim-cli/scripts/msim.py capture C:/work/x.ms14 C:/work/shots
```

关键坑：

- 自绘按钮对 `SendMessage(BM_CLICK)` 没反应，必须用 `mouse_event` 点按钮中心（脚本已实现）。
- UAC 提权框不能自动点，要用户手动确认。
- 若隔离桌面 UIPI 拦截键鼠，改在主桌面会话里操作。

`capture` 输出通常是 `outdir/xxx_circuit.png`（电路图）和 `outdir/xxx_XSC1.png`（示波器）。

## 示波器调参（抓到能用为止）

| 症状 | 改法 |
|---|---|
| 一条平线 | `trigger` 从 `none` 改成 `auto` |
| 波形削顶、看不出趋势 | 调小 `a_scale`；必要时加 `a_offset` 把基线移进屏幕 |
| 波形太密看不清 | 换 `timebase`，或设 `x_offset` 平移 |
| 积分电路斜坡幅度太小 | A 通道用 `200mV` 一档，并设 `a_offset: -2` 下移基线 |
| 微分尖峰太窄 | `timebase` 用 `500us`，`x_offset` 平移到跳变处 |

每抓一张都要看图确认：波形形状是否符合理论、幅值占几格、档位文字是否可读。不合格就改 spec 重抓。

## 游标

抓完可在 XML 层写游标位置。`decode` 后找 `CURSORPOS_0` / `CURSORPOS_1`，把 `Data="-2.e+020"`（未设置值）改成时间秒数，例如 `0.015`、`0.01525`，再 `encode` 回 .ms14。这样截图里能直接读到 T1/T2 和两个通道的电压。

## 截图整理

电路图截图若四周空白太多，按"块密度"裁剪：把图缩成 12~16 px 的小块，统计非背景像素，取超过阈值的小块边界，四周各留 30 px。裁剪后目视确认接地符号和示波器探线没被切掉。

截图统一放一个文件夹，按 `序号_电路或波形_截图.png` 命名，便于同时交付文档和原图。

## 数值兜底

`sim` 有时因为对话框卡住而不出 CSV。纯数值验证可以写 `.cir` 用 `spice` 通道：

```
* RC integrator tau=10ms
V1 vin 0 PULSE(-2 4 0 1u 1u 2m 5m)
R1 vin vout 20k
C1 vout 0 0.5u
.end
```

再 `python vendor/multisim-cli/scripts/msim.py spice file.cir --cmd "tran 2u 60m"`。注意 PULSE 的四个时间参数必须与 FGEN 的频率/占空比严格对应，写错会导致波形方向和幅值对不上。
