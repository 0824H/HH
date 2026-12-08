# 电路实验仿真与报告助手

技术标识：`circuit-lab-report`

一个 WorkBuddy 用户级 skill，覆盖电子电路实验从读指导书、Multisim 真实仿真截图、理论核对实验数据，到把结果回填进 docx 实验报告的完整流程。

## 安装

把整个 `circuit-lab-report/` 目录复制到 `~/.workbuddy/skills/circuit-lab-report/` 即可。之后提到"完成实验报告""用 Multisim 仿真并截图""核对实验数据"会自动触发。

## 内容

- `SKILL.md` — 六阶段工作流、能力边界、故障速查
- `scripts/` — 对话框处理、docx 图片替换、理论值核对、报告导出、截图裁剪
- `references/` — Multisim 工作流、docx 回填细节、一阶电路公式、完整案例
- `assets/` — 电路 spec 与图片映射模板

详见 `SKILL.md`。

