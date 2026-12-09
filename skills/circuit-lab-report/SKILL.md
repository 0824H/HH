---
name: circuit-lab-report
description: >-
  Electronics lab report assistant: simulate circuits in Multisim, capture real
  screenshots, verify measured data against RC/RLC theory, and fill the .docx
  report (tables, discussion questions, summary). Use for 完成/填写实验报告,
  Multisim 仿真截图, 核对实验数据 — RC/RL transients, resonance, diode
  clippers. Requires Windows + licensed Multisim 14.x.
agent_created: true
---

# 电路实验仿真与报告助手

> Display name: **Circuit Lab Simulation & Report Assistant**
> Technical id: `circuit-lab-report`

## 适用平台

本 skill **不绑定任何特定的 AI 工具**，只要求 agent 同时具备两个能力：**能执行 shell 命令**、**能读写本地文件**。满足这两点的都能用。

- 本文件 `SKILL.md` 是纯 Markdown 流程说明。支持 skill 机制的 agent（WorkBuddy、Claude Code 等）会自动加载它；不支持的（Cursor、Codex CLI、Aider、自建 agent）直接把本文件内容贴进对话或 `AGENTS.md`，效果一样。
- 所有脚本只依赖 Python 标准库（`click_dialogs.py` 额外用 Windows 自带的 `ctypes`），不需要装框架 SDK。
- 安装路径见 `INSTALL.md`，各 agent 的差异只在那一个目录上。

**唯一的硬约束是 Windows + 已授权的 NI Multisim 14.x**——这是仿真软件本身的限制，换任何 agent 都绕不过去。与 agent 平台无关。

## 最高优先级：四条铁律（违反即任务失败）

这四条是硬约束，任何情况下都不能打折，尤其是环境不满足时：

1. **必须真实仿真并截图。** 截图只能来自 Multisim 真实窗口（`msim capture` 或用户手动截）。**禁止用 matplotlib / 画图代码 / SVG 伪造电路图和示波器面板**。截不到就停下来说明原因、请用户自己截。
   - 截图必须是**原始单张**：不许把一个实验的电路图、仪表读数、波形拼接成一张大图，不许用 PIL 在图上加中文标题、箭头或说明条。技术上来自真仿真也不行——加工过的图会被当成假的退回来。
   - 一个位置需要同时展示电路、读数、波形时，**分别插入多张原图**，一图一段；幅频和相频也分两张放，不左右拼。
   - 同一张原图不许在不同小节重复使用（例如 2(1) 和 2(2) 都放同一张电路图），会被当成凑数。
2. **必须填真实数据。** 报告表格里的数值来自 Multisim 仿真（`msim sim` 的 CSV / 示波器读数），再与理论公式核对。**禁止把理论值直接当"实测值"填进去冒充仿真结果**，也禁止估算、编造。
3. **必须按报告要求把截图放上。** 报告有几个图片空位就放几张，一张都不能少，且每张图要对上它那一节的电路/波形。放完逐张目视检查清晰度和比例。
4. **必须把该写的都写完。** 空着的表格、思考题、实验总结、结论一律填好。**禁止留空、禁止写"略"/"同上"、禁止只写一半**。

> 如果环境不满足（见阶段零），正确做法是**立即停止并如实告诉用户缺什么**，而不是降低标准凑一份交差。一份"看起来完整但图是画的、数是编的"的报告，比"如实告知做不了"糟糕得多。

## 快速开始

```
接到实验报告任务
   ├─ 阶段零：跑 preflight.py 门禁 → FAIL 就停手并告知，不许伪造
   ├─ 材料含多个实验？ → 只做用户指定的那个，其余不动
   ├─ 先把原件复制到工作目录/桌面，原件只读不碰
   ├─ 有指导截图/PPT 参数？ → 照抄参数，不用"标准值"替换
   ├─ 需要仿真图？ → 走 Multisim 流程，抓真实截图，不画示意图
   ├─ 报告里有表？ → 用 rc_theory.py 逐格核对，数值来自 sim
   ├─ 报告里有空位？ → 图、表、思考题、总结全部填满
   └─ 交付前 → 导出 PDF 逐页看，对照验收清单逐项打勾
```

**最小交付清单**：① 成品 docx（原件未改） ② 仿真截图文件夹 ③ 数据核对结论 ④ 明确说明哪些内容没动。

## 概述

把"照着实验指导做仿真、再把结果写进报告"做对，难点不在电路本身，而在四个容易翻车的环节：参数是否照指导书、截图是否真实可读、表格数据是否经得起理论核对、回填 docx 时图和表是否被搞坏。本流程按这几个环节组织，并用阶段零的门禁和最后的验收清单把"真实、完整"两条底线卡死。

## 核心原则（先记住，再动手）

1. **绝不修改原始文件。** 指导书和报告模板一律复制后改副本，原始文件保持只读。
2. **参数以指导材料为唯一真值。** 教材里"标准 RC 电路"的常用参数（如 1 kΩ + 1 µF）通常和本校指导书不同。指导书说 2.5 kΩ + 0.1 µF 就用 2.5 kΩ + 0.1 µF；说"用函数信号发生器、电位器调 Rw"就不要用理想脉冲源和固定电阻。
3. **只要真实截图，不画示意图。** 见铁律 1。
4. **表格每个数字都要能被公式复算，且来自真实仿真。** 见铁律 2。
5. **一次只做一个实验。** 指导 PPT 常把实验三、实验四放在一起，只完成被指定的那个。
6. **宁可如实说做不了，也不交假报告。** 见四条铁律。

## 能力边界

本 skill 是"实验报告流程"而不是万能电路绘图器，两部分能力不同：

- **搭电路**：走内置 `multisim-cli` 的 spec JSON → .ms14，能覆盖元件库里有的器件。元件库约 233 项，含 R/L/C、二极管/稳压管、LED、MOSFET/JFET/IGBT、运放、各类电源、示波器/万用表/函数发生器等。只要电路能用该 CLI 的 netlist 语法描述，就可以搭；不支持手绘自由布线或直接在 Multisim GUI 里点元件截图。
- **数据核对**：`rc_theory.py` 只覆盖一阶 RC/RL 的三类典型表格。二阶、谐振、运放、晶体管等实验仍可沿用整套流程（读指导 → 搭电路 → 真实截图 → 回填报告），但表格验证需要自己补公式，不能直接套一阶脚本。
- **非电路实验**（如纯理论计算、单片机程序）不适用。

**环境前提（重要）**：本 skill 的仿真与截图依赖本机安装并授权 **NI Multisim 14.x**（Windows 独占商业软件，无法随 skill 分发）。如果 `preflight.py` 报 Multisim 未安装或未授权，必须请用户先装好 Multisim——此时**不能**用任何方式伪造截图或数据来"完成"报告。遇到元件库里没有的器件，先 `parts list <关键词>` 查；确实没有就如实说明。

## 工作流

### 阶段零：环境门禁（强制，不可跳过）

做任何事之前先跑：

```bash
python scripts/preflight.py
```

- 输出 `环境就绪` / 退出码 0：继续。
- 输出 `STOP` / 退出码非 0：**立即停止**，把缺失项和它的 `fix` 如实告诉用户，请用户处理。多数依赖可用下面命令自动修，但 Multisim 本体必须用户自己装：
  ```bash
  python vendor/multisim-cli/scripts/msim.py setup --capture
  python vendor/multisim-cli/scripts/msim.py doctor   # 复查
  ```
- 需要结构化结果时用 `python scripts/preflight.py --json`。

门禁同时检查**当前 Python 解释器**有没有 `python-docx`（回填报告必需）。注意 `capture` 需要的 `pywin32 / numpy / scipy` 也在同一个解释器里查——如果出现"docx 有了但 capture 缺依赖"，说明你在两个 Python 之间来回切。**最省事的做法是让一个 Python 装齐全部依赖**，后续所有命令都用它：

```bash
python -m pip install python-docx Pillow pywin32 numpy scipy
```

内置工具链位于 `vendor/multisim-cli/`，入口是 `vendor/multisim-cli/scripts/msim.py`。本 skill 自包含，不需要也不应该去别处找 `msim.py`。所有 `msim` 命令都指这个入口。

### 阶段一：读指导材料，把要求拆成清单

1. 读取原始材料，按文件类型选手段（本流程不绑定具体工具，agent 自带的文档工具优先）：
   - `.docx`：`python scripts/dump_report.py 材料.docx`（只需 python-docx）
   - `.pptx`：`pip install python-pptx` 后用 python-pptx 提取文字；装不上时退回解压读 `ppt/slides/slideN.xml` 里的 `<a:t>` 节点
   - `.pdf`：`pdftotext`、`pymupdf`（`pip install pymupdf`）或任意可用工具
   - 目标文件是图片/扫描件：用 agent 自己的读图能力直接看
2. 提取四类信息并记录：
   - 每个电路的元件参数（R、C、信号源频率/幅值/占空比/偏置、电位器百分比）
   - 表格的标题、表头每一列的含义（是 τ、2τ…还是 tp/5、2tp/5…）
   - 需要回答的思考题条目
   - 报告里预留的图片位置（哪张图对应哪个电路，**数清楚一共几个**）
3. 材料中的截图如果给了参考波形，记录下来作为验收标准（幅值范围、波形形状、方向）。

**关键判断**：表头是 `tp/5 … tp` 这种形式时，说明测的是一段充放电过程内的取值，必须先算出稳态谷值和峰值，再代入指数式，不能直接套 0→US 的阶跃公式。

### 阶段二：准备环境

1. 复制报告模板到工作目录和桌面，源文件不动：
   ```bash
   cp "源.docx" "工作副本.docx"
   ```
   若副本保存时报 `PermissionError / err=5`，说明源文件是只读属性，对**副本**去掉只读：
   ```python
   os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
   ```
2. 用 `scripts/docx_media.py list 报告.docx` 列出图片槽位与 rId 映射，记下报告里**所有**图片空位。

### 阶段三：搭电路并抓真实截图

按 `references/multisim-workflow.md` 执行。要点：

- 元件参数写进 spec JSON 的 netlist 行；信号源优先用函数信号发生器 `FGEN`（截图里才有参数栏可看）。
- `msim build` → `msim capture`。**capture 必须与 `scripts/click_dialogs.py` 同时运行**，否则 Multisim 的启动/许可对话框会阻塞导致超时。
- 示波器 `trigger` 一律设 `auto`，设 `none` 会得到一条平线。
- 抓完立刻用看图工具检查三件事：波形有没有削顶、幅值占了几格、档位文字是否可读。不达标就调 `a_scale`/`b_scale`/`a_offset`/`timebase` 重新抓，不要将就。
- 用 `msim sim ... --csv` 导出数值，作为表格数据的来源；再用 `rc_theory.py` 核对。
- **截图数量必须与报告图片空位数量一致**，逐张对上它那一节。

### 阶段四：核对数据

1. 用 `scripts/rc_theory.py` 算出理论值：
   ```bash
   python scripts/rc_theory.py step --us 2 --tau 0.25 --values "1.26,1.73,1.90,1.96,1.99"
   python scripts/rc_theory.py integrator --high 4 --low -2 --tp 2 --period 5 --tau 10 --values "0.20,0.35,0.50,0.63,0.76"
   python scripts/rc_theory.py diff --amp 3.2 --tau 0.22 --tp 2.5 --values=-0.33,-0.035,-0.0036,0,0
   ```
   注意：报告值以负号开头时必须用 `--values=...` 这种等号写法，否则 argparse 会把它当成命令行选项而报错。
2. 逐格看偏差列。偏差超过最低位读数精度（通常是半格）时，判定为错误，追查是参数错、表头理解错还是截图方向反了。
3. 图形与数据方向不一致时（例如表格是负尖峰、截图却是正尖峰），以仿真电路的实际接法为准确认，再决定改图还是改表。
4. 结论写清楚每张表的值是怎么来的（例如"从稳态谷值 0.05 V 充到峰值 0.76 V"），方便答辩。

### 阶段五：回填报告

按 `references/docx-report-editing.md` 执行。要点：

- 图片用 zip 级替换，**同时按新图真实宽高比修正 `wp:extent`/`a:ext`**，否则图会被横向拉伸、字变扁宽。用 `scripts/docx_media.py` 完成。
- **每一个图片空位都要填入对应的真实截图**，不许留空、不许重复用同一张图凑数。
- 文字答案按 run 级替换（`para.runs[0].text = new`，其余 run 清空），保留原格式。
- **所有空位都要填**：思考题、实验总结、结论、表格，一个不留。
- 表格若出现单元格内换行，用 Word COM 的 `AutoFitBehavior(1)` 修列宽。
- 答学生口吻：短句、第一人称、允许口语化的不确定（"大概是""看着像"），不要"综上所述""由此可见"这类腔调。

### 阶段六：交付前验收（逐项打勾，缺一不可）

1. **图**：报告里每张图都是 Multisim 真实截图（不是画的）、清晰、比例正常、对上了它那一节；截图文件夹里的张数与报告空位数一致。
2. **数**：每张表的每格数值都有 `sim` 数据或示波器读数支撑，并通过 `rc_theory.py` 核对。
3. **文字**：思考题、总结、结论等所有空位都填了，没有"略"/留空。
4. **原件**：确认原始模板未被修改。
5. **排版**：导出 PDF 逐页看清晰度、比例、图题与正文是否连贯、有无大片空白、表格有无换行挤压。
6. **校验**：用 `scripts/docx_media.py verify` 确认截图确实嵌入。
7. **汇报**：说明改了哪几张图、哪几处文字，数据核对结论，以及哪些内容没动（例如未涉及的实验四）。

只要 1~4 有任何一项没达标，就不算完成，回去补齐——不要用"大致完成"糊弄。

## 常见故障速查

| 现象 | 原因 | 处理 |
|---|---|---|
| preflight 报 STOP | Multisim/32位Python/元件库缺失 | 按各项 `fix`；Multisim 本体需用户自装并授权；依赖可用 `msim.py setup --capture` |
| capture 一直超时 | Multisim 启动/许可对话框挡住 | 并行跑 `scripts/click_dialogs.py` |
| 万用表屏幕显示 `----` | 仿真已停止读数清零，或停在电阻档、信号模式是 DC | `sim_time` 设 8s；XML 改 `NI_EWB_MEASUREMENT_MODE`（1电压/0电流）和 `NI_EWB_SIGNAL_MODE`（0=AC）；F5 运行后 F6 暂停再抓 |
| 波形只扫到左半屏 | 在仿真运行中抓的图，示波器还在扫描 | 等停止后抓，或用 F6 暂停法；用像素跨度自检是否低于 70% 屏宽 |
| 波形是一条平线 | 示波器 `trigger` 为 `none`；或 A 通道接了元件下端（≈地） | 改 `auto`；A 通道接上端 `vmid` |
| 波形被切平、看不出趋势 | 通道刻度太大或偏置不对 | 调小 `a_scale`，用 `a_offset` 移进屏幕 |
| 保存 docx 报 err=5 / PermissionError | 文件只读，或正被 Word/预览占用 | 副本去只读；被占用时先写临时文件再 `os.replace`，失败则另存 `_新版` |
| Word COM 打不开路径含中文全角括号的文件 | COM 对 `（）` 路径解析失败 | 复制成纯 ASCII 文件名再操作 |
| 文档里的图被横向拉宽 | 原 `wp:extent` 的宽高比与新图不符 | 用 `scripts/docx_media.py replace`，它会按新图比例改尺寸 |
| 同一张图在文档里出现两次 | 多个小节复用了同一张原图 | 换一张不同视角/仪器配置的原图；zip 层查 media 哈希重复 |
| 表格单元格文字被挤成两行 | 列宽不足 | `AutoFitBehavior(1)` 按内容自适应 |
| 图片标签显示成方块 | Pillow 默认字体不含中文 | 报告用图本来就不该加字；确实要加时显式指定系统中文字体：Windows `C:/Windows/Fonts/msyh.ttc`，macOS `/System/Library/Fonts/PingFang.ttc` |

## 资源

### scripts/

- `scripts/preflight.py` — **环境门禁**，任务前必跑；FAIL 则停止并如实告知，禁止伪造。
- `scripts/click_dialogs.py` — 轮询并点掉阻塞式对话框（`#32770`）。作为后台进程与 capture 同时启动。
- `scripts/docx_media.py` — docx 内嵌图片工具：`list` 列出 media 与 rId 映射；`replace` 按映射替换并自动修正显示宽高比；`verify` 校验截图是否嵌入。
- `scripts/rc_theory.py` — 一阶电路三张典型表格的理论值计算与逐格比对（阶跃响应、积分斜坡、微分尖峰）。
- `scripts/dump_report.py` — 导出报告全部段落与表格，用于定位待填空位。
- `scripts/crop_shots.py` — 按块密度裁掉电路截图四周空白，不切掉接地符号。

### vendor/

- `vendor/multisim-cli/` — 内置仿真工具链（自包含，随 skill 分发）。入口 `scripts/msim.py`，命令见其自带 SKILL.md；安装/环境见 `references/setup.md`。

### assets/

- `assets/spec.example.json` — Multisim 电路 spec 模板（FGEN + RC + 示波器）。
- `assets/media_map.example.json` — 图片替换映射模板。

### references/

- `references/multisim-workflow.md` — spec JSON 写法、示波器调参、截图验收标准（工具链已内置）。
- `references/docx-report-editing.md` — docx 回填的底层操作与坑（zip 结构、run 级改写、表格自适应、PDF 复核）。
- `references/theory-formulas.md` — RC/RL 一阶电路公式、三张表的口径定义与换算。
- `references/worked-example.md` — 实验三「一阶电路的动态响应分析」完整案例：参数、spec、档位、数据核对、回填与交付。

### 根目录

- `INSTALL.md` — 各 agent 的安装方式（WorkBuddy / Claude Code / Cursor / Codex / 通用）与移植说明。
- `README.md` — 项目简介、运行环境、验收清单一页速览。
