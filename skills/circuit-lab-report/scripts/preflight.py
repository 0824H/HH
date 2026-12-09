#!/usr/bin/env python3
"""环境门禁：做任何实验报告任务前必须先跑本脚本。

检查 Multisim 是否安装并授权、32 位 Python、截图依赖、元件库是否就绪。
只要 doctor 的 ok 不为 true，就以非零退出码返回，并在 stdout 打印
"禁止合成截图/禁止估算数据" 的硬性提示。AI 看到 FAIL 必须停下来
如实告知用户缺什么，绝不能用画图代码伪造示波器面板、绝不能把理论
值冒充仿真值、绝不能跳过留空的表格和思考题。

用法（任意 Python 3.10+，无需第三方库）：
    python scripts/preflight.py
    python scripts/preflight.py --json     # 输出结构化 JSON 供程序解析
退出码：0 = 环境就绪；2 = 环境不达标（必须停止任务）。
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
MSIM = SKILL / "vendor" / "multisim-cli" / "scripts" / "msim.py"

BANNER = (
    "===== 环境门禁 FAIL ====="
)

# 与平台无关的 Python 依赖：(显示名, import 名, 是否必需, 修复命令, 用途)
PY_DEPS = [
    ("python-docx", "docx", True,
     "python -m pip install python-docx", "docx 读写、报告回填"),
    ("Pillow", "PIL", False,
     "python -m pip install Pillow", "截图裁剪、图片格式转换（可选）"),
]


def check_python_libs():
    """检查当前解释器能否 import 这些库。不依赖任何平台特有的环境变量。"""
    checks = []
    for dist, mod, required, fix, used_by in PY_DEPS:
        try:
            proc = subprocess.run(
                [sys.executable, "-c", f"import {mod}"],
                capture_output=True, text=True, timeout=60,
            )
            ok = proc.returncode == 0
            detail = "已安装" if ok else "未安装，当前解释器无法 import"
        except Exception as e:  # noqa: BLE001
            ok, detail = False, f"探测失败：{e}"
        checks.append({
            "name": f"Python 库 {dist}",
            "ok": ok,
            "required": required,
            "detail": detail,
            "needed_by": used_by,
            "fix": None if ok else fix,
        })
    return checks


def run_doctor():
    if not MSIM.exists():
        return None, f"内置工具链缺失：{MSIM}\n请确认 skill 完整解压，vendor/multisim-cli 目录必须存在。"
    try:
        proc = subprocess.run(
            [sys.executable, str(MSIM), "doctor"],
            capture_output=True, text=True, timeout=120,
        )
    except Exception as e:  # noqa: BLE001
        return None, f"运行 doctor 失败：{e}"
    out = proc.stdout.strip()
    # doctor 输出为 JSON，可能夹带少量日志行，取第一个 { 到最后一个 }
    i, j = out.find("{"), out.rfind("}")
    if i < 0 or j < 0:
        return None, f"doctor 未返回 JSON。stdout={out[:800]} stderr={proc.stderr[:800]}"
    try:
        return json.loads(out[i:j + 1]), None
    except json.JSONDecodeError as e:
        return None, f"doctor JSON 解析失败：{e}\n原始输出：{out[:800]}"


def human_report(data):
    lines = []
    ok = bool(data.get("ok"))
    lines.append(f"doctor.ok = {ok}")
    for c in data.get("checks", []):
        if c.get("ok"):
            mark = "OK "
        elif c.get("required", True):
            mark = "MISS"
        else:
            mark = "OPT "
        lines.append(f"  [{mark}] {c.get('name')}: {c.get('detail')} "
                     f"(用于 {c.get('needed_by', '-')})")
        if not c.get("ok") and c.get("fix"):
            lines.append(f"         修复: {c['fix']}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="实验报告任务的环境门禁")
    ap.add_argument("--json", action="store_true", help="输出结构化 JSON")
    args = ap.parse_args()

    data, err = run_doctor()
    if err:
        result = {"ok": False, "stage": "doctor", "error": err,
                  "verdict": "STOP", "reason": "无法完成环境自检，禁止继续实验任务。"}
        code = 2
    else:
        # doctor 里标注"（可选）"的检查不应拦停任务（如 node_decoder 只影响 parts fetch）
        for c in data.get("checks", []):
            text = f"{c.get('needed_by') or ''} {c.get('detail') or ''}"
            if "可选" in text:
                c["required"] = False
        # 合并本机 Python 库检查（python-docx 必需、Pillow 可选）
        data.setdefault("checks", []).extend(check_python_libs())
        hard_fail = [c for c in data["checks"]
                     if not c.get("ok") and c.get("required", True)]
        ok = bool(data.get("ok")) and not hard_fail
        data["ok"] = ok
        missing = [c for c in data.get("checks", []) if not c.get("ok")]
        result = {
            "ok": ok,
            "stage": "doctor",
            "missing": [c.get("name") for c in missing],
            "verdict": "GO" if ok else "STOP",
            "reason": ("环境就绪，可以开始搭电路与真实截图。"
                       if ok else "环境不达标，必须停止并如实告知用户缺什么；"
                                 "严禁画示意图冒充截图、严禁把理论值当仿真值、"
                                 "严禁跳过空表格和思考题。"),
            "doctor": data,
        }
        code = 0 if ok else 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if data and not err:
            print(human_report(data))
        else:
            print(err)
        print(result["reason"])
        if code != 0:
            print("提示：多数缺失项可用  python <skill>/vendor/multisim-cli/scripts/msim.py setup --capture  修复；"
                  "Multisim 本身需用户自行安装并授权。")

    # 两组退出码语义一致，调用方只需看是否为 0
    sys.exit(0 if result["verdict"] == "GO" else 2)


if __name__ == "__main__":
    main()
