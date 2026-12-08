---
name: circuit-lab-report
description: 电子电路实验的仿真与实验报告填写流程。当用户要求"完成某某实验报告""填写实验报告的表格和思考题""用 Multisim 仿真电路并截图""核对学生实验数据是否与波形一致"时使用，尤其涉及一阶/二阶动态电路（RC 充放电、微分、积分、阶跃响应）、RL 电路、谐振电路、二极管限幅等课程实验。覆盖从读指导书、搭 Multisim 电路、抓真实示波器截图、按理论核对表格数据，到把截图与答案回填进 docx 的完整链路。
agent_created: true
---

# 电路实验仿真与报告助手

> 显示名称：**电路实验仿真与报告助手**
> 技术标识：`circuit-lab-report`（用户级 skill，自动触发）

## 快速开始

```
接到实验报告任务
   ├─ 材料含多个实验？ → 只做用户指定的那个，其余不动
   ├─ 先把原件复制到工作目录/桌面，原件只读不碰
   ├─ 有指导截图/PPT 参数？ → 照抄参数，不用"标准值"替换
   ├─ 需要仿真图？ → 走 Multisim 流程，抓真实截图，不画示意图
   ├─ 报告里有表？ → 用 rc_theory.py 逐格核对
   └─ 回填后 → 导出 PDF 逐页看，再交付
```

**最小交付清单**：① 成品 docx（原件未改） ② 仿真截图文件夹 ③ 数据核对结论 ④ 明确说明哪些内容没动。

## 概述

把"照着实验指导做仿真、再把结果写进报告"做对，难点不在电路本身，而在四个容易翻车的环节：参数是否照指导书、截图是否真实可读、表格数据是否经得起理论核对、回填 docx 时图和表是否被搞坏。本流程按这四个环节组织。

## 核心原则（先记住，再动手）

1. **绝不修改原始文件。** 指导书和报告模板一律复制后改副本，原始文件保持只读。
2. **参数以指导材料为唯一真值。** 教材里"标准 RC 电路"的常用参数（如 1 kΩ + 1 µF）通常和本校指导书不同。指导书说 2.5 kΩ + 0.1 µF 就用 2.5 kΩ + 0.1 µF；说"用函数信号发生器、电位器调 Rw"就不要用理想脉冲源和固定电阻。
3. **只要真实截图，不画示意图。** 用 Multisim 实跑后抓示波器窗口，图里要能看清参数栏和档位。
4. **表格每个数字都要能被公式复算。** 交付前逐格对比理论值，误差应在读数精度内。
5. **一次只做一个实验。** 指导 PPT 常把实验三、实验四放在一起，只完成被指定的那个。

## 能力边界

本 skill 是"实验报告流程"而不是万能电路绘图器，两部分能力不同：

- **搭电路**：走 `multisim-cli` 的 spec JSON → .ms14，能覆盖元件库里有的器件。本机元件库约 233 项，含 R/L/C、二极管/稳压管、LED、MOSFET/JFET/IGBT、运放、各类电源、示波器/万用表/函数发生器等。只要电路能用该 CLI 的 netlist 语法描述，就可以搭；不支持手绘自由布线或直接在 Multisim GUI 里点元件截图。
- **数据核对**：`rc_theory.py` 只覆盖一阶 RC/RL 的三类典型表格。二阶、谐振、运放、晶体管等实验仍可沿用整套流程（读指导 → 搭电路 → 真实截图 → 回填报告），但表格验证需要自己补公式，不能直接套一阶脚本。
- **非电路实验**（如纯理论计算、单片机程序）不适用。

遇到元件库里没有的器件，先 `parts list <关键词>` 查；确实没有就如实说明，不要伪造截图。

## 工作流

### 阶段一：读指导材料，把要求拆成清单

1. 用 `workbuddy-pptx`（.pptx）或 `workbuddy-office-routing`（.docx）读取原始材料。
2. 提取四类信息并记录：
   - 每个电路的元件参数（R、C、信号源频率/幅值/占空比/偏置、电位器百分比）
   - 表格的标题、表头每一列的含义（是 τ、2τ…还是 tp/5、2tp/5…）
   - 需要回答的思考题条目
   - 报告里预留的图片位置（哪张图对应哪个电路）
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
2. 确认 Multisim 可用（见 `references/multisim-workflow.md`）：定位 `multisim-cli`，跑 `doctor`，必要时 `parts init`。
3. 用 `scripts/docx_media.py list 报告.docx` 列出图片槽位与 rId 映射。

### 阶段三：搭电路并抓真实截图

按 `references/multisim-workflow.md` 执行。要点：

- 元件参数写进 spec JSON 的 netlist 行；信号源优先用函数信号发生器 `FGEN`（截图里才有参数栏可看）。
- `build` → `capture`。**capture 必须与 `scripts/click_dialogs.py` 同时运行**，否则 Multisim 的启动/许可对话框会阻塞导致超时。
- 示波器 `trigger` 一律设 `auto`，设 `none` 会得到一条平线。
- 抓完立刻用看图工具检查三件事：波形有没有削顶、幅值占了几格、档位文字是否可读。不达标就调 `a_scale`/`b_scale`/`a_offset`/`timebase` 重新抓，不要将就。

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
- 文字答案按 run 级替换（`para.runs[0].text = new`，其余 run 清空），保留原格式。
- 表格若出现单元格内换行，用 Word COM 的 `AutoFitBehavior(1)` 修列宽。
- 答学生口吻：短句、第一人称、允许口语化的不确定（"大概是""看着像"），不要"综上所述""由此可见"这类腔调。

### 阶段六：交付前自检

1. 导出 PDF 逐页看图：清晰度、比例、图题与正文是否连贯、有无大片空白。
2. 用 `scripts/docx_media.py verify` 校验截图确实换进去了。
3. 交付物齐全：桌面成品文档 + 一个截图文件夹（按"序号_电路/波形_截图.png"命名）。
4. 汇报时说明：改了哪几张图、哪几处文字，数据核对结论，以及哪些内容没动（例如未涉及的实验四）。

## 常见故障速查

| 现象 | 原因 | 处理 |
|---|---|---|
| capture 一直超时 | Multisim 启动/许可对话框挡住 | 并行跑 `scripts/click_dialogs.py` |
| 波形是一条平线 | 示波器 `trigger` 为 `none` | 改 `auto` |
| 波形被切平、看不出趋势 | 通道刻度太大或偏置不对 | 调小 `a_scale`，用 `a_offset` 移进屏幕 |
| 保存 docx 报 err=5 | 文件只读或正被 Word/WPS 打开 | 去掉只读属性；先关闭占用它的程序 |
| Word COM 打不开路径含中文全角括号的文件 | COM 对 `（）` 路径解析失败 | 复制成纯 ASCII 文件名再操作 |
| 文档里的图被横向拉宽 | 原 `wp:extent` 的宽高比与新图不符 | 用 `scripts/docx_media.py replace` |
| 表格单元格文字被挤成两行 | 列宽不足 | `AutoFitBehavior(1)` 按内容自适应 |

## 资源

### scripts/

- `scripts/click_dialogs.py` — 轮询并点掉阻塞式对话框（`#32770`）。作为后台进程与 capture 同时启动。
- `scripts/docx_media.py` — docx 内嵌图片工具：`list` 列出 media 与 rId 映射；`replace` 按映射替换并自动修正显示宽高比；`verify` 校验截图是否嵌入。
- `scripts/rc_theory.py` — 一阶电路三张典型表格的理论值计算与逐格比对（阶跃响应、积分斜坡、微分尖峰）。
- `scripts/dump_report.py` — 导出报告全部段落与表格，用于定位待填空位。
- `scripts/crop_shots.py` — 按块密度裁掉电路截图四周空白，不切掉接地符号。

### assets/

- `assets/spec.example.json` — Multisim 电路 spec 模板（FGEN + RC + 示波器）。
- `assets/media_map.example.json` — 图片替换映射模板。

### references/

- `references/multisim-workflow.md` — multisim-cli 的定位、spec JSON 写法、示波器调参、截图验收标准。
- `references/docx-report-editing.md` — docx 回填的底层操作与坑（zip 结构、run 级改写、表格自适应、PDF 复核）。
- `references/theory-formulas.md` — RC/RL 一阶电路公式、三张表的口径定义与换算。
- `references/worked-example.md` — 实验三「一阶电路的动态响应分析」完整案例：参数、spec、档位、数据核对、回填与交付。
