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
| 一条平线 | `trigger` 从 `none` 改成 `auto`；A 通道接了元件**下端**（≈地）也会是平线，改接上端 `vmid` |
| 波形削顶、看不出趋势 | 调小 `a_scale`；必要时加 `a_offset` 把基线移进屏幕 |
| 波形太密看不清 | 换 `timebase`，或设 `x_offset` 平移 |
| 积分电路斜坡幅度太小 | A 通道用 `200mV` 一档，并设 `a_offset: -2` 下移基线 |
| 微分尖峰太窄 | `timebase` 用 `500us`，`x_offset` 平移到跳变处 |
| 波形只铺满左边一小段 | 这张是仿真**运行中**抓的，示波器还在扫描。等仿真停止后再抓，或按下面的暂停法 |

每抓一张都要看图确认：波形形状是否符合理论、幅值占几格、档位文字是否可读。不合格就改 spec 重抓。

**波形完整性自动自检**（比肉眼靠谱）：读图后统计彩色像素（红/蓝通道）在显示区的水平跨度，低于 70% 屏宽就说明没扫满，重抓。

```python
from PIL import Image
im = Image.open(p).convert("RGB"); w,h = im.size; px = im.load()
xs = [x for x in range(int(w*0.02), int(w*0.70))
      if sum(1 for y in range(int(h*0.10), int(h*0.58), 2)
             if (px[x,y][0] > 100 or px[x,y][2] > 100) and px[x,y][1] < 120) > 2]
print("跨度", (xs[-1]-xs[0]) if xs else 0, "屏宽比例", (xs[-1]-xs[0])/(w*0.68) if xs else 0)
```

## 仪表读数：必须在仿真运行/暂停态抓

万用表在**仿真停止后会回到 `----`**，所以 `capture` 那种"跑完再截"的方式拿不到读数。四个坑都得避开：

1. **`sim_time` 太短**：默认几十毫秒，仿真几秒就跑完并自动停止。把 spec 的 `sim_time` 设成 `8s`（够长即可），留出抓图窗口。
2. **档位不对**：新建的万用表默认停在**电阻档**，屏幕上就是 `----`。builder 不管这个，要在 `.ms14` 解出来的 XML 里改两个键：
   - `NI_EWB_MEASUREMENT_MODE`：`1` = 电压档，`0` = 电流档，`2` = 电阻档
   - `NI_EWB_SIGNAL_MODE`：`0` = AC，`1` = DC。测交流必须设 `0`，只改档位不改信号模式仍然是 `----`
3. **抓图时机**：打开设计 → `F5` 运行 → 等 3 秒 → `F6` **暂停** → 抓面板。暂停后波形定格铺满、读数保留，一张图同时满足"完整波形"和"有效读数"。
4. **读数会随运行时刻轻微浮动**：多抓几张取稳定值，并让电压/电流互相自洽（电阻上 U/I 应等于 R）来验证没读错。

推荐一次性挂齐所需表（如 RLC 串联挂 UR/UL/UC/I 四个表），同一时刻抓，数据才属于同一次测量——分几次测再拼表格，读数之间会有对不上的小偏差。


## 游标

抓完可在 XML 层写游标位置。`decode` 后找 `CURSORPOS_0` / `CURSORPOS_1`，把 `Data="-2.e+020"`（未设置值）改成时间秒数，例如 `0.015`、`0.01525`，再 `encode` 回 .ms14。这样截图里能直接读到 T1/T2 和两个通道的电压。

## 截图整理

**只交原始单张，不拼接、不加字。** 这是硬要求，也是实际被退回来的原因：

- 报告里的每张图必须是 Multisim 直接导出的**单张**截图。不要把一个实验的电路图、仪表读数、波形拼成一张大图，也不要用 PIL 在图上加中文标题、箭头、说明条。
- 拼接和加字在技术上仍然来自真实仿真，但交上去就是"加工过的图"，会被当成假的。要展示电路+读数和波形，就**分别插入多张原图**，一图一段。
- 频率特性这类有两张曲线（幅频、相频）的，分别放两张，不要左右拼成一张。
- 桌面/交付目录里不要混放加工图：把旧拼图移到 `_旧版拼合图(未采用)/` 子目录，主目录只留原图。
- 同一张原图不要在不同小节重复用（例如 2(1) 和 2(2) 都放同一张电路图），会被当成凑数。换一张不同仪器配置或不同视角的截图；实在只有一张，就说明是同一电路。

**重复用图自检**（zip 层看 media 哈希）：

```python
import zipfile, hashlib, collections
z = zipfile.ZipFile(docx_path)
d = collections.defaultdict(list)
for n in z.namelist():
    if n.startswith("word/media/"):
        d[hashlib.md5(z.read(n)).hexdigest()].append(n)
print([v for v in d.values() if len(v) > 1] or "无重复")
```

电路图截图若四周空白太多，按"块密度"裁剪：把图缩成 12~16 px 的小块，统计非背景像素，取超过阈值的小块边界，四周各留 30 px。裁剪后目视确认接地符号和示波器探线没被切掉。

截图统一放一个文件夹，按 `序号_实验_内容.png` 命名（如 `4_谐振_电压表UL=219.775V.png`），文件名带读数，便于同时交付文档和原图、也方便逐张核对表格。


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
