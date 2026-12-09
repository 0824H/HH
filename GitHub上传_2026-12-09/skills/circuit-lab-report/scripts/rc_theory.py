#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""一阶电路实验表格的理论值计算与逐格比对。

三类最常见的表格：
  step        阶跃响应，测 τ/2τ/3τ/4τ/5τ 处的 uC
  integrator  积分电路，在 tp/5 … tp 各点测 uC（方波输入，稳态充放电）
  diff        微分电路，在 tp/5 … tp 各点测 uR（跳变后指数衰减）

用 --values 传入报告里已填的读数，给出理论值、偏差和判定。
时间参数与 τ 统一用毫秒，电压用伏特。

示例：
    python rc_theory.py step --us 2 --tau 0.25 --values "1.26,1.73,1.90,1.96,1.99"
    python rc_theory.py integrator --high 4 --low -2 --tp 2 --period 5 --tau 10 \
        --values "0.20,0.35,0.50,0.63,0.76"
    python rc_theory.py diff --amp 3.2 --tau 0.22 --tp 2.5 \
        --values "-0.33,-0.035,-0.0036,0,0"
"""

import argparse
import math
import sys


def parse_values(text):
    if not text:
        return None
    out = []
    for tok in text.replace("，", ",").split(","):
        tok = tok.strip()
        if tok:
            out.append(float(tok))
    return out


def fmt(v):
    a = abs(v)
    if a >= 1:
        return "%.3f" % v
    if a >= 0.01:
        return "%.4f" % v
    return "%.5f" % v


def print_table(title, times, theory, values, unit="ms"):
    print(title)
    print("-" * 68)
    head = "%-10s %-14s" % ("t(%s)" % unit, "理论值(V)")
    if values:
        head += " %-14s %-12s %s" % ("报告值(V)", "偏差(V)", "判定")
    print(head)
    print("-" * 68)

    worst = 0.0
    for i, (t, th) in enumerate(zip(times, theory)):
        line = "%-10.3f %-14s" % (t, fmt(th))
        if values and i < len(values):
            v = values[i]
            d = v - th
            worst = max(worst, abs(d))
            tol = max(5e-3, abs(th) * 0.02)  # 半格或 2%
            verdict = "OK" if abs(d) <= tol else "偏大"
            line += " %-14s %-12s %s" % (fmt(v), fmt(d), verdict)
        print(line)
    print("-" * 68)
    if values:
        print("最大绝对偏差 %.5f V%s\n" % (worst, "" if worst < 0.01 else "  ← 建议复查"))


def cmd_step(a):
    tau = a.tau
    times = [k * tau for k in (1, 2, 3, 4, 5)]
    theory = [a.us * (1 - math.exp(-t / tau)) for t in times]
    print("阶跃响应  uC(t) = US·(1 - e^(-t/τ))，US = %g V，τ = %g ms" % (a.us, tau))
    print("充电峰值 US = %.3f V；到达峰值的时间 5τ = %.3f ms\n" % (a.us, 5 * tau))
    print_table("各时刻取值", times, theory, parse_values(a.values))
    return 0


def cmd_integrator(a):
    high, low, tp, period, tau = a.high, a.low, a.tp, a.period, a.tau
    a1 = math.exp(-tp / tau)
    b1 = math.exp(-(period - tp) / tau)
    u_valley = (low + b1 * (high - low) - a1 * b1 * high) / (1 - a1 * b1)
    u_peak = high - a1 * (high - u_valley)

    print("积分电路  输入：高 %g V 持续 %g ms，低 %g V 持续 %g ms；τ = %g ms"
          % (high, tp, low, period - tp, tau))
    print("稳态谷值 u_min = %.4f V，稳态峰值 u_max = %.4f V" % (u_valley, u_peak))
    print("充电段 uC(t) = %g - (%g - u_min)·e^(-t/%g)\n" % (high, high, tau))

    times = [k * tp / 5.0 for k in (1, 2, 3, 4, 5)]
    theory = [high - (high - u_valley) * math.exp(-t / tau) for t in times]
    print_table("充电段各时刻取值（t 从充电起点算）", times, theory, parse_values(a.values))
    return 0


def cmd_diff(a):
    tau, tp, amp = a.tau, a.tp, a.amp
    sign = -1.0 if a.sign < 0 else 1.0
    print("微分电路  跳变幅度 %g V，τ = %g ms，半周期 tp = %g ms" % (amp, tau, tp))
    print("uR(t) = %s·%g·e^(-t/τ)，τ ≪ tp 时表现为跳变瞬间的尖峰\n"
          % ("-" if sign < 0 else "+", amp))
    print("一个 τ 后衰减到 %.1f%%，3τ 后 %.2f%%，5τ 后 %.2f%%\n"
          % (100 * math.exp(-1), 100 * math.exp(-3), 100 * math.exp(-5)))

    times = [k * tp / 5.0 for k in (1, 2, 3, 4, 5)]
    theory = [sign * amp * math.exp(-t / tau) for t in times]
    print_table("各时刻取值（t 从跳变时刻算）", times, theory, parse_values(a.values))
    return 0


def main():
    ap = argparse.ArgumentParser(description="一阶电路实验表格理论值计算")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("step", help="阶跃响应表")
    p1.add_argument("--us", type=float, required=True, help="阶跃幅度(V)")
    p1.add_argument("--tau", type=float, required=True, help="时间常数(ms)")
    p1.add_argument("--values", default=None, help="报告值，按 τ…5τ 顺序")

    p2 = sub.add_parser("integrator", help="积分电路表")
    p2.add_argument("--high", type=float, required=True, help="输入高电平(V)")
    p2.add_argument("--low", type=float, required=True, help="输入低电平(V)")
    p2.add_argument("--tp", type=float, required=True, help="高电平持续时间(ms)")
    p2.add_argument("--period", type=float, required=True, help="信号周期(ms)")
    p2.add_argument("--tau", type=float, required=True, help="时间常数(ms)")
    p2.add_argument("--values", default=None, help="报告值，按 tp/5…tp 顺序")

    p3 = sub.add_parser("diff", help="微分电路表")
    p3.add_argument("--amp", type=float, required=True, help="输入跳变幅度(V)")
    p3.add_argument("--tau", type=float, required=True, help="时间常数(ms)")
    p3.add_argument("--tp", type=float, required=True, help="半周期(ms)")
    p3.add_argument("--sign", type=int, default=-1, help="-1 负尖峰（默认），1 正尖峰")
    p3.add_argument("--values", default=None, help="报告值，按 tp/5…tp 顺序")

    args = ap.parse_args()
    return {"step": cmd_step, "integrator": cmd_integrator, "diff": cmd_diff}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
