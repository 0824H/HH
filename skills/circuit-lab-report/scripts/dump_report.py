#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出 docx 的全部段落与表格，用于快速摸清报告结构、定位待填空位。

用法：
    python dump_report.py 报告.docx
    python dump_report.py 报告.docx --tables-only
    python dump_report.py 报告.docx --out dump.txt

注意：只依赖 python-docx（pip install python-docx）。若当前解释器没装，
换一个装了的解释器来跑即可，脚本不依赖任何平台特有的环境变量。
"""

import argparse
import os
import sys


def main():
    ap = argparse.ArgumentParser(description="导出 docx 段落与表格")
    ap.add_argument("docx")
    ap.add_argument("--tables-only", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    try:
        from docx import Document
    except ImportError:
        raise SystemExit(
            "缺少 python-docx。装一下再跑：\n"
            "  python -m pip install python-docx\n"
            "装了多个 Python 的话，换成装了该库的那个解释器。"
        )

    d = Document(args.docx)
    lines = []
    if not args.tables_only:
        for i, p in enumerate(d.paragraphs):
            t = p.text.strip()
            if t:
                lines.append("%4d | %s" % (i, t))
        lines.append("")

    for ti, tb in enumerate(d.tables):
        lines.append("=== 表 %d（%d 行 × %d 列）===" % (ti + 1, len(tb.rows), len(tb.columns)))
        for r in tb.rows:
            cells = [c.text.strip().replace("\n", " ") for c in r.cells]
            lines.append(" | ".join(cells))
        lines.append("")

    text = "\n".join(lines)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(text)
        print("已写入 %s" % os.path.abspath(args.out))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
