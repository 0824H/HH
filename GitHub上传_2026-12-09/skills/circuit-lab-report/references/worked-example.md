# 完整案例：实验三「一阶电路的动态响应分析」

这是一个已经走通全流程的真实例子，用来对照新任务。所有数值来自 Multisim 真实仿真截图，并经理论复算。

## 1. 指导材料里的参数

材料：`实验3、4暂态过程+谐振电路.pptx`（含实验三和实验四，**只做实验三**）+ 实验报告模板 docx。

| 电路 | 指导参数 |
|---|---|
| 阶跃响应 | 200 Hz、占空比 30%（tp=1.5 ms）、幅值 1 V、偏置 1 V；R=2.5 kΩ、C=0.1 µF，τ=0.25 ms |
| 积分电路 | 200 Hz、占空比 40%（tp=2 ms）、幅值 3 V、偏置 1 V；R=20 kΩ、C=0.5 µF，τ=10 ms |
| 微分电路 | 200 Hz、占空比 50%（tp=2.5 ms）、幅值 1.6 V、偏置 0；R=470 Ω、C=0.47 µF，τ=0.22 ms |
| 图3-9 | 在上述阶跃电路上加 1N4001 二极管 + 200 Ω |

关键教训：最初用的是理想 PULSE 源 + 固定电阻，截图里看不到频率/占空比/偏置，被指出"数据和 PPT 不一样"。改成 FGEN 函数信号发生器 + 电位器后才符合要求。

## 2. 四个 spec 的 netlist 核心行

```
* 阶跃
XFG1 vin 0 0 FGEN WAVE=SQUARE FREQ=200 AMPLITUDE=1 OFFSET=1 DUTY=30
R1 vin vout 2.5k
C1 vout 0 0.1u
XSC1 vout vin 0 nc1 0 nc2 OSCILLOSCOPE

* 积分
XFG1 vin 0 0 FGEN WAVE=SQUARE FREQ=200 AMPLITUDE=3 OFFSET=1 DUTY=40
R1 vin vout 20k
C1 vout 0 0.5u

* 微分
XFG1 vin 0 0 FGEN WAVE=SQUARE FREQ=200 AMPLITUDE=1.6 OFFSET=0 DUTY=50
C1 vin n2 0.47u
R1 n2 0 470

* 图3-9
XFG1 vin 0 0 FGEN WAVE=SQUARE FREQ=200 AMPLITUDE=1 OFFSET=1 DUTY=30
D1 vin n2 1N4001
R2 n2 0 200
R1 n2 vout 2.5k
C1 vout 0 0.1u
```

## 3. 示波器档位（真实截图上要能看清）

| 电路 | timebase | A 通道 | B 通道 | 备注 |
|---|---|---|---|---|
| 阶跃 | 500 µs | 1 V | 1 V | `trigger: auto` |
| 积分 | 500 µs | 200 mV | 2 V | `a_offset: -2` 把斜坡移进屏幕；一开始用 500 mV 看不清、没加 offset 会削顶 |
| 微分 | 500 µs | 1 V | 1 V | `x_offset: 1` 平移到跳变处 |
| 图3-9 | 500 µs | 1 V | 1 V | 负半周被二极管削掉 |

`trigger` 设成 `none` 会得到一条平线，必须 `auto`。

## 4. 三张表的核对结果

用 `scripts/rc_theory.py` 逐格复算，全部通过：

- 表3-1（阶跃）：1.26 / 1.73 / 1.90 / 1.96 / 1.99 V，对应 2(1−e^(−k))，k=1…5；峰值 2.00 V、到达时间 5τ=1.25 ms
- 表3-2（积分）：0.20 / 0.35 / 0.50 / 0.63 / 0.76 V，来自稳态谷值 0.048 V → 峰值 0.764 V 的充电段
- 表3-3（微分）：−0.33 / −0.035 / −0.0036 / ≈0 / ≈0 V，来自 −3.2e^(−t/0.22ms)

表3-3 最初截图是正尖峰，与表格负值方向不符，重抓了下降沿的负尖峰才对上。

## 5. 回填与交付

- 用 `docx_media.py list --dir` 按 MD5 找到 6 个图片槽位：`image25/27/29/30/32/34`
- 替换后按新图真实宽高比修 `wp:extent`（原图被横向拉伸约 1.58 倍，示波器文字是扁的）
- Word COM 对含中文全角括号 `（）` 的路径打不开，复制到 ASCII 名 `final2.docx` 处理后再放回
- 三张表用 `AutoFitBehavior(1)` 解决"1.99 V""−0.035 V"被挤成两行的问题
- 导出 PDF 逐页目视复核，再按哈希确认 6 张截图全部嵌入

**交付物**：桌面 `实验3 一阶电路的动态响应分析（已填写）.docx` + 桌面 `实验3仿真截图/`（6 张 PNG）。原始文档、实验四内容均未改动。
