# 安装与移植说明

本 skill 不绑定特定 AI 工具。要求只有两条：agent **能执行 shell 命令**、**能读写本地文件**。
除此之外，唯一的环境限制是 **Windows + 已授权的 NI Multisim 14.x**（仿真软件本身的限制，无法绕开）。

---

## 一、先决条件（所有平台通用）

1. **Windows 10/11**（Multisim 只有 Windows 版）
2. **NI Multisim 14.x**，已安装并完成授权
3. **Python 3.9+**，能执行 `python`
4. Python 库：`python-docx`（回填报告必需）、`Pillow`（截图裁剪）、
   `pywin32` / `numpy` / `scipy`（抓截图时的 COM 与数值处理）

```bash
python -m pip install python-docx Pillow pywin32 numpy scipy
```

**建议用一个 Python 装齐这些**。如果 docx 装在一个解释器、pywin32 装在另一个，门禁会报"docx 有了但 capture 缺依赖"这种撕裂状态，命令行里就得来回切解释器，很容易出错。

`multisim-cli` 工具链已内置在 `vendor/multisim-cli/`，**不用另外装**。

装完先自检：

```bash
python scripts/preflight.py
```

输出 `环境就绪` 才能开始；输出 `STOP` 就按提示补依赖。多数依赖可以用
`python vendor/multisim-cli/scripts/msim.py setup --capture` 自动装好，但 Multisim 本体必须自己装。

---

## 二、按 agent 选安装方式

### 1. WorkBuddy

解压后把 `circuit-lab-report/` 整个目录放到：

```
%USERPROFILE%\.workbuddy\skills\circuit-lab-report\
```

重启会话即自动加载，提到"做实验报告""用 Multisim 仿真截图"会自动触发。

### 2. Claude Code

放到用户级 skills 目录（路径以该工具文档为准，通常是）：

```
%USERPROFILE%\.claude\skills\circuit-lab-report\
```

`SKILL.md` 的 frontmatter 已符合通用 Agent Skills 规范（`name` + `description`），可直接被识别。
多出来的 `agent_created` 字段会被忽略，无害。

### 3. Cursor / Codex CLI / Aider / 自建 agent（不支持 skills 目录）

这些工具没有 skills 机制，跳过目录约定，任选一种：

- **项目级**：把 `SKILL.md` 的内容追加到项目根目录的 `AGENTS.md`（或 `.cursor/rules/*.mdc`），
  同时把 `scripts/`、`vendor/`、`references/` 放在项目里，并告诉 agent 它们的相对路径。
- **直接贴**：把 `SKILL.md` 全文粘进对话，开头加一句：
  "按下面这份流程做，脚本在 `<绝对路径>/scripts/`，仿真工具在 `<绝对路径>/vendor/multisim-cli/scripts/msim.py`。"

两种方式效果一样——`SKILL.md` 本来就是写给 AI 读的流程文档，不依赖任何加载器。

### 4. 只能聊天的 AI（网页版对话）

用不了。它无法执行命令，也就无法启动 Multisim、跑仿真、改 docx。
可以把 `references/theory-formulas.md` 拿来问公式，但做不了整套流程。

---

## 三、移植时要改的地方

本版本已经把平台专属依赖清掉了，正常情况下**不需要改任何东西**。如果换到特殊环境，只有这几处可能要看：

| 位置 | 说明 |
|---|---|
| `scripts/*.py` | 只用标准库；`click_dialogs.py` 依赖 Windows `ctypes`，非 Windows 环境该脚本不可用（反正也没 Multisim） |
| 中文字体 | 只有"给图片加中文标签"时才需要，且报告用图本来就不该加字。Windows 用 `C:/Windows/Fonts/msyh.ttc`，macOS 用 `/System/Library/Fonts/PingFang.ttc` |
| Python 解释器 | 装了 python-docx 的那个即可。用虚拟环境时把 `<venv>/Scripts/python.exe` 当作 `python` |
| 路径分隔符 | 脚本内部统一用 `pathlib`，正反斜杠都认 |

---

## 四、能力边界（不是安装问题，但要知道）

- **能搭什么**：元件库里有的器件（约 233 项，R/L/C、二极管、三极管、运放、各类电源、示波器/万用表/函数发生器等）。用 spec JSON 的 netlist 语法描述，自动布线。**不支持手绘自由布线**。
- **数据核对覆盖范围**：`rc_theory.py` 只覆盖一阶 RC/RL 的三类典型表（阶跃、积分斜坡、微分尖峰）。二阶、谐振、运放、晶体管等实验可以走完整流程，但表格验证要自己补公式。
- **非电路实验**（纯理论计算、单片机程序）不适用。

---

## 五、第一次跑，建议这样验证

```bash
# 1. 环境门禁
python scripts/preflight.py

# 2. 元件库是否就绪（首次可能需要 parts init）
python vendor/multisim-cli/scripts/msim.py doctor

# 3. 拿一个小电路试 build（assets/spec.example.json 是现成模板）
python vendor/multisim-cli/scripts/msim.py build assets/spec.example.json --preview preview.png

# 4. 试抓一张真实截图（必须同时开 click_dialogs，否则会被启动对话框卡住）
python scripts/click_dialogs.py 300 --title Multisim &
python vendor/multisim-cli/scripts/msim.py capture out.ms14 shots
```

第 4 步能拿到 `shots/*_circuit.png`，说明整条链路通了，可以正式做报告。
