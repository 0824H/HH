# 电路实验仿真与报告助手

技术标识：`circuit-lab-report`

一个 WorkBuddy 用户级 skill，覆盖电子电路实验从读指导书、Multisim 真实仿真截图、理论核对实验数据，到把结果回填进 docx 实验报告的完整流程。

## 安装

把整个 `circuit-lab-report/` 目录复制到 `~/.workbuddy/skills/circuit-lab-report/` 即可。之后提到"完成实验报告""用 Multisim 仿真并截图""核对实验数据"会自动触发。

## 运行环境（重要）

- 仿真与截图依赖本机安装并授权 **NI Multisim 14.x**（Windows 独占商业软件，无法随 skill 分发）。没有它就无法做真实仿真截图。
- `multisim-cli` 工具链**已内置在 `vendor/multisim-cli/`**，无需另外下载或 pip 安装。
- 每次做任务前先跑 `python scripts/preflight.py` 做环境门禁：报 STOP 就必须先按提示装依赖（多数可用 `python vendor/multisim-cli/scripts/msim.py setup --capture` 自动完成），绝不伪造截图或数据。

## 内容

- `SKILL.md` — 四条铁律、阶段零环境门禁、六阶段工作流、能力边界、故障速查、交付验收清单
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
