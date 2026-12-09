# Circuit Lab Simulation & Report Assistant

一个**平台无关**的 AI agent skill：在 Multisim 里真搭电路、抓真实截图、用理论公式核对数据，最后把图和答案回填进 .docx 实验报告。

A platform-agnostic agent skill for electronics lab work: build the circuit in Multisim, capture real screenshots, verify measured data against theory, then fill the `.docx` report.

## 它解决什么问题

做电路实验报告最费时间的不是电路本身，而是四件容易翻车的事：

1. 参数要照指导书抄，不能套教材"标准值"
2. 截图必须来自真实仿真窗口，不能画示意图
3. 表格每个数都要能被公式复算
4. 回填 docx 时图片别被拉伸、空位别漏填

这个 skill 把整套流程固定成六个阶段（环境门禁 → 读材料 → 搭电路截图 → 核对数据 → 回填报告 → 验收），并用四条铁律卡死"真实、完整"两条底线。

## 适用实验

- 一阶动态电路：RC 充放电、微分、积分、阶跃响应
- RL 电路、二阶电路
- RLC 串联谐振（幅频/相频、Q 值）
- 二极管限幅、钳位

## 目录

```
skills/circuit-lab-report/
├── SKILL.md              主流程：四条铁律、六阶段工作流、故障速查、验收清单
├── INSTALL.md            各 agent 的安装方式与移植说明
├── README.md             简介与运行环境
├── scripts/              环境门禁、对话框处理、docx 图片替换、理论核对、报告导出
├── references/           Multisim 工作流、docx 回填细节、公式、完整案例
├── assets/               spec 与图片映射模板
└── vendor/multisim-cli/  内置仿真工具链（纯 Python，自包含）
```

## 安装

见 `skills/circuit-lab-report/INSTALL.md`。一句话版本：把整个 `circuit-lab-report/` 目录放进你的 agent 的 skills 目录；不支持 skills 机制的，把 `SKILL.md` 并入项目根的 `AGENTS.md` 或直接贴进对话。

## 运行环境（唯一的硬性限制）

- **Windows** + **已授权的 NI Multisim 14.x**。Multisim 是 Windows 独占商业软件，无法随 skill 分发，也不能用其它仿真软件替代。
- 其余依赖都是纯 Python：`python-docx`（回填报告）、`Pillow`（截图裁剪）、`pywin32 / numpy / scipy`（抓图，可选）。
- 每次任务前先跑 `python scripts/preflight.py` 做环境门禁；报 STOP 就按提示装依赖，绝不伪造截图或数据。

## 验收清单

1. 每张图都是 Multisim 真实截图，清晰、比例正确、对上对应章节
2. 每个数值都有仿真数据支撑，并通过理论公式核对
3. 思考题、总结、结论全部填满，没有留空或"略"
4. 原始模板未被修改

## 打包下载

`电路实验仿真与报告助手.zip` 是完整 skill 目录的压缩包，解压即用。

## Topics

multisim · circuit-simulation · lab-report · docx · ai-agent · agent-skill · electronics · rc-circuit
