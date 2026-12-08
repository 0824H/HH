#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""docx 内嵌图片工具：列出槽位、按映射替换、校验替换结果。

为什么不用 python-docx 直接插图：报告模板里的图片常套在固定尺寸文本框中，
重新 add_picture 会破坏版式、丢掉图题和题注编号。直接替换 word/media 下
的字节流最稳，但必须同时修正显示宽高比，否则新图会被按旧图比例拉伸
（典型现象：字变扁变宽）。

用法：
    python docx_media.py list 报告.docx
    python docx_media.py list 报告.docx --dir 截图目录
    python docx_media.py replace 报告.docx map.json --out 输出.docx
    python docx_media.py verify 输出.docx 截图目录

map.json 形如：
    {"word/media/image25.png": "C:/work/shots/1_circuit.png"}
键就是 list 输出的条目名。
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

MEDIA_RE = re.compile(r"^word/media/", re.I)
BLOCK_RE = re.compile(r"<wp:(inline|anchor)\b.*?</wp:\1>", re.S)


def read_rels(z):
    """返回 {rId: 'word/media/imageN.png'}"""
    try:
        rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
    except KeyError:
        return {}
    out = {}
    for m in re.finditer(r'<Relationship\b[^>]*>', rels):
        tag = m.group(0)
        rid = re.search(r'Id="([^"]+)"', tag)
        tgt = re.search(r'Target="([^"]+)"', tag)
        if not (rid and tgt):
            continue
        target = tgt.group(1).lstrip("/")
        if not target.startswith("word/"):
            target = "word/" + target
        out[rid.group(1)] = target
    return out


def md5(data):
    return hashlib.md5(data).hexdigest()


def image_size(data):
    if not HAS_PIL:
        return None
    try:
        import io
        return Image.open(io.BytesIO(data)).size
    except Exception:
        return None


def list_media(path, extra_dir=None):
    z = zipfile.ZipFile(path)
    rels = read_rels(z)
    refs = {}
    for rid, target in rels.items():
        refs.setdefault(target, []).append(rid)

    names = sorted(n for n in z.namelist() if MEDIA_RE.match(n))
    print("%-28s %9s %-11s %-11s %s" % ("条目", "字节", "像素", "MD5(前8)", "rId"))
    print("-" * 90)
    hashes = {}
    for n in names:
        data = z.read(n)
        h = md5(data)
        hashes[h] = n
        size = image_size(data)
        px = "%dx%d" % size if size else "-"
        rids = ",".join(refs.get(n, [])) or "(未引用)"
        print("%-28s %9d %-11s %-11s %s" % (n, len(data), px, h[:8], rids))

    if extra_dir:
        print("\n与目录 %s 的比对：" % extra_dir)
        for fn in sorted(os.listdir(extra_dir)):
            p = os.path.join(extra_dir, fn)
            if not os.path.isfile(p):
                continue
            h = md5(open(p, "rb").read())
            hit = hashes.get(h)
            print("  %-40s %s" % (fn, ("= " + hit) if hit else "（文档中不存在此图）"))
    return 0


def encode_like(src_path, target_entry):
    """把新图编码成与目标条目一致的格式，避免扩展名与真实格式不符。"""
    ext = os.path.splitext(target_entry)[1].lower()
    raw = open(src_path, "rb").read()
    if not HAS_PIL:
        return raw
    try:
        im = Image.open(src_path)
    except Exception:
        return raw

    if im.format and ("." + im.format.lower()) == ext:
        return raw
    if ext == ".jpeg" and im.format == "JPEG":
        return raw

    import io
    buf = io.BytesIO()
    if ext in (".jpg", ".jpeg"):
        im.convert("RGB").save(buf, "JPEG", quality=95)
    elif ext == ".png":
        im.save(buf, "PNG")
    elif ext == ".gif":
        im.convert("P", palette=Image.ADAPTIVE, colors=256).save(buf, "GIF")
    elif ext == ".bmp":
        im.save(buf, "BMP")
    else:
        return raw  # emf/wmf/svg 无法转换，原样写入
    return buf.getvalue()


def fix_extent(doc, rid, new_w, new_h):
    """按新图真实宽高比修正该 rId 所在块的显示高度，宽度保持不变。"""
    if not (new_w and new_h):
        return doc, None
    tag = 'r:embed="%s"' % rid
    idx = doc.find(tag)
    if idx < 0:
        return doc, None

    start = end = kind = None
    for m in BLOCK_RE.finditer(doc):
        if m.start() <= idx < m.end():
            start, end, kind = m.start(), m.end(), m.group(1)
            break
    if start is None:
        return doc, None

    block = doc[start:end]
    m = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', block)
    if not m:
        return doc, None
    cx = int(m.group(1))
    cy = int(round(cx * float(new_h) / float(new_w)))

    block = re.sub(r'(<wp:extent cx="\d+" cy=")\d+(")',
                   lambda mm: mm.group(1) + str(cy) + mm.group(2), block, count=1)
    block = re.sub(r'(<a:ext cx="\d+" cy=")\d+(")',
                   lambda mm: mm.group(1) + str(cy) + mm.group(2), block)
    return doc[:start] + block + doc[end:], (cx, cy)


def replace(path, map_path, out_path=None):
    mapping = json.load(open(map_path, encoding="utf-8"))
    z = zipfile.ZipFile(path)
    rels = read_rels(z)
    doc = z.read("word/document.xml").decode("utf-8")
    entry_to_rid = {v: k for k, v in rels.items()}

    prepared = {}
    for entry, src in mapping.items():
        entry = entry.replace("\\", "/")
        if not entry.startswith("word/"):
            entry = "word/" + entry.lstrip("/")
        if not os.path.exists(src):
            raise SystemExit("找不到新图：%s" % src)
        data = encode_like(src, entry)
        prepared[entry] = data

        rid = entry_to_rid.get(entry)
        if rid is None:
            print("警告：%s 未被 document.xml 引用，仅替换字节流" % entry)
            continue
        size = image_size(data)
        if size:
            doc, ext = fix_extent(doc, rid, size[0], size[1])
            if ext:
                print("%-12s %-24s 显示尺寸 %dx%d EMU" % (rid, entry, ext[0], ext[1]))
            else:
                print("警告：%s 未找到图片块，未修正比例" % rid)

    out_path = out_path or path
    tmp = out_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in z.infolist():
            data = doc.encode("utf-8") if item.filename == "word/document.xml" \
                else prepared.get(item.filename, z.read(item.filename))
            zout.writestr(item, data)
    z.close()

    try:
        os.chmod(out_path, 0o666)
    except Exception:
        pass
    if os.path.exists(out_path) and os.path.abspath(tmp) != os.path.abspath(out_path):
        os.replace(tmp, out_path)
    else:
        shutil.move(tmp, out_path)
    print("已保存 %s（%d 字节）" % (out_path, os.path.getsize(out_path)))
    return 0


def verify(path, shot_dir):
    z = zipfile.ZipFile(path)
    media = {}
    for n in z.namelist():
        if MEDIA_RE.match(n):
            media[md5(z.read(n))] = n
    ok = True
    for fn in sorted(os.listdir(shot_dir)):
        p = os.path.join(shot_dir, fn)
        if not os.path.isfile(p):
            continue
        h = md5(open(p, "rb").read())
        hit = media.get(h)
        print("%-42s -> %s" % (fn, hit or "未嵌入！"))
        ok = ok and bool(hit)
    print("\n结论：%s" % ("全部截图已正确嵌入" if ok else "存在未嵌入的图，请检查"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="docx 内嵌图片查看/替换/校验")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("list", help="列出所有图片条目")
    p1.add_argument("docx")
    p1.add_argument("--dir", default=None, help="顺带比对该目录下的图片")

    p2 = sub.add_parser("replace", help="按 JSON 映射替换图片并修正比例")
    p2.add_argument("docx")
    p2.add_argument("map")
    p2.add_argument("--out", default=None)

    p3 = sub.add_parser("verify", help="校验目录里的图是否都已嵌入")
    p3.add_argument("docx")
    p3.add_argument("dir")

    args = ap.parse_args()
    if args.cmd == "list":
        return list_media(args.docx, args.dir)
    if args.cmd == "replace":
        return replace(args.docx, args.map, args.out)
    return verify(args.docx, args.dir)


if __name__ == "__main__":
    sys.exit(main())
