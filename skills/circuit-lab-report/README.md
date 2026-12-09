# 电路实验仿真与报告助手

**Circuit Lab Simulation & Report Assistant** · 技术标识：`circuit-lab-report`

一个**平台无关**的 agent skill，覆盖电子电路实验从读指导书、Multisim 真实仿真截图、理论核对实验数据，到把结果回填进 docx 实验报告的完整流程。

不绑定特定 AI 工具：只要 agent 能执行 shell 命令、能读写本地文件就能用。WorkBuddy、Claude Code、Cursor、Codex CLI、Aider 或自建 agent 都行，差异只在"把目录放哪"这一件事上——见 `INSTALL.md`。

## 安装

见 **`INSTALL.md`**。一句话版本：把整个 `circuit-lab-report/` 目录放进你的 agent 的 skills 目录；不支持 skills 机制的，把 `SKILL.md` 并入项目根的 `AGENTS.md` 或直接贴进对话。

## 运行环境（唯一的硬性限制）

- **Windows** + **已授权的 NI Multisim 14.x**。Multisim 是 Windows 独占商业软件，无法随 skill 分发，也不能用其它仿真软件替代。这两条是软件本身的限制，换任何 agent 都绕不过去。
- `multisim-cli` 工具链**已内置在 `vendor/multisim-cli/`**，纯 Python，无需另外下载或 pip 安装。
- docx 相关脚本只需 `python-docx`；截图裁剪需要 `Pillow`。
- 每次做任务前先跑 `python scripts/preflight.py` 做环境门禁：报 STOP 就必须先按提示装依赖（多数可用 `python vendor/multisim-cli/scripts/msim.py setup --capture` 自动完成），绝不伪造截图或数据。

## 内容

- `SKILL.md` — 四条铁律、阶段零环境门禁、六阶段工作流、能力边界、故障速查、交付验收清单
- `INSTALL.md` — 各 agent 的安装方式与移植说明
- `scripts/preflight.py` — 环境门禁，任务前必跑；不达标就拦停，禁止伪造
- `scripts/` — 对话框处理、docx 图片替换、理论值核对、报告导出、截图裁剪
- `vendor/multisim-cli/` — 内置仿真工具链（自包含）
- `references/` — Multisim 工作流、docx 回填细节、一阶电路公式、完整案例
- `assets/` — 电路 spec 与图片映射模板

## 交付验收清单（AI 必须逐项打勾）

1. 报告里每张图都是 Multisim 真实截图，清晰、比例正确、对上对应章节；张数与图片空位数一致。
2. 每张表每个数值都有仿真数据支撑，并通过理论公式核对。
3. 思考题、总结、结论等所有空位都填满，没有留空或"略"。
4. 原始模板未被修改。

详见 `SKILL.md`。
