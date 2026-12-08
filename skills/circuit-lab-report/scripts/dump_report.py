#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出 docx 的全部段落与表格，用于快速摸清报告结构、定位待填空位。

用法：
    python dump_report.py 报告.docx
    python dump_report.py 报告.docx --tables-only
    python dump_report.py 报告.docx --out dump.txt

注意：不要用普通 python 跑，先用能 import docx 的解释器。本机可用
$TENCENT_DOCX_PYTHON；找不到时脚本会给出提示。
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
            "缺少 python-docx。请改用带该库的解释器，例如：\n"
            '  "$TENCENT_DOCX_PYTHON" dump_report.py 报告.docx'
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
