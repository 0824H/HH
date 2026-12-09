# 把结果回填进实验报告 docx

## 读与写

只需要能 `import docx` 的 Python 解释器（`pip install python-docx`）。哪个解释器装了它就用哪个：

```bash
python scripts/dump_report.py "报告.docx"
```

若当前 `python` 里没有 docx，脚本会提示；换到装了 python-docx 的解释器再跑即可。有的环境用虚拟环境管理，例如 `<venv>/Scripts/python.exe`（Windows）或 `<venv>/bin/python`（macOS/Linux），直接把它当 `python` 用。

```python
from docx import Document
d = Document(path)
for i, p in enumerate(d.paragraphs):
    print(i, p.text)
```

**先复制再改。** 原模板常是只读属性（444），`shutil.copy2` 会把只读也带过去，保存时报 win32 err=5。对副本解除：

```python
import os, stat
os.chmod(copy_path, stat.S_IWRITE | stat.S_IREAD)
```

## 图片：走 zip 层，不要 add_picture

模板里的图一般嵌在固定尺寸的文本框/段落中，重新插图会丢图题和编号。正确做法是只替换 `word/media/` 下的字节流，并用本 skill 的 `scripts/docx_media.py`：

```bash
python scripts/docx_media.py list 报告.docx --dir 截图目录
```

输出会列出每个媒体条目的字节数、像素、MD5 和引用它的 rId。首次定位槽位时，用 MD5 把"文档里现有的示意图"和"旧截图"匹配上，就能知道哪个槽位对应哪张图。

写映射文件：

```json
{
  "word/media/image25.png": "C:/work/shots/1_circuit.png",
  "word/media/image27.png": "C:/work/shots/2_wave.png"
}
```

然后：

```bash
python scripts/docx_media.py replace 报告.docx map.json --out 新报告.docx
```

脚本会做两件事：

1. 替换字节流；若新图格式与目标扩展名不一致，会用 PIL 转成同名格式（避免扩展名与真实内容不符导致 Word 打开报错）。
2. 找到该 rId 所在的 `<wp:inline>`/`<wp:anchor>` 块，把 `<wp:extent cy>` 和 `<a:ext cy>` 按新图真实宽高比重算，**宽度保持不变**。

第 2 步不能省：原图的 `wp:extent` 是按旧图比例设的，直接换字节流会把新图横向拉伸（典型现象：示波器上的字变成扁宽的）。此前实测拉伸比约 1.58 倍。

替换后校验：

```bash
python scripts/docx_media.py verify 新报告.docx 截图目录
```

## 文字：run 级替换

整段重写会丢字体、字号、缩进。保留第一个 run 的格式，清空其余 run：

```python
para = d.paragraphs[idx]
para.runs[0].text = new_text
for r in para.runs[1:]:
    r.text = ""
```

插入新段落时复制相邻段落的格式：

```python
p = insert_paragraph_after(prev_para, text)
copy_format_from(prev_para, p)
```

**插入段落会让后续索引整体偏移。** 要改多处（尤其是同时插文字和图片）时，先把所有目标段落对象一次性取出来，再统一操作：

```python
p59, p66, p73 = [d.paragraphs[i] for i in (59, 66, 73)]   # 先取
p59.insert_paragraph_after("...")                          # 后插
```

`Paragraph` 对象绑定的是 XML 节点，插入新段落不会让它失效，但 `d.paragraphs[66]` 这种按索引临时取会指错位置——这是思考题答案插到题目中间、总结顺序错乱的头号原因。

**先探测 python-docx 是不是阉割版。** 有的环境装的是定制版，`para._element`、`docx.oxml.OxmlElement`、`qn` 都被移除，一用就抛异常。写复杂脚本前先探：

```python
from docx.oxml import OxmlElement   # 抛 ImportError/AttributeError 就是阉割版
```

阉割版只能走高层 API：`insert_paragraph_after()`、`add_run().add_picture()`、`run.font.east_asia_name`、`run.bold`。够用，但别写底层 XML 操作。

答案要写成学生口吻：短句、第一人称、允许"大概是""看着像"这类不确定；删掉"综上所述""由此可见""本实验验证了"这类模板腔。公式和技术术语要保留，不能为了口语化把关键结论也删了。

## 实验总结：三块分开，不要混成一段

报告里"实验总结（必写）"的要求通常写着"实验总结、误差分析、心得体会及其它"。很多模板只留一两个空段，容易把三样混着写成一坨。正确做法是拆成三个带小标题的块：

```
实验总结
  做了什么、看到什么现象、关键结论（引用自己测到的数）

误差分析
  误差来源逐条列：元件标称偏差、信号源内阻/幅值漂移、探头电容、
  万用表交流档精度、光标靠眼睛卡……并说明偏差算不算超限

心得体会
  具体的一件事：哪个概念原来不懂、哪步操作折腾了几次，
  不要写"加深了理解""培养了动手能力"这种空话
```

- 小标题单独成段并加粗（`run.bold = True`），正文另起一段。
- 三块都是口语化正文，不许出现"综上所述"。
- 段落不够就 `insert_paragraph_after` 补，别硬塞进一段用换行分隔——导出后仍然是一段，看起来没分开。
- 同一份材料若有两个实验，两个都要按这个结构各写一遍。

## 表格：修列宽

单元格文字被挤成两行时，用 Word COM 按内容自适应：

```python
import win32com.client as w
app = w.Dispatch("Word.Application"); app.Visible = False
d = app.Documents.Open(r"C:\work\report.docx")
for i in (1, 2, 3):
    d.Tables(i).AutoFitBehavior(1)   # wdAutoFitContent
d.Save()
d.Close(False)
```

**Word COM 打不开含中文全角括号 `（）` 的路径。** 遇到这种情况把文件复制成纯 ASCII 文件名（如 `report.docx`）再处理，处理完再复制回目标路径。

Word 若正打开该文件，zip 替换可能失败。先关掉已保存的文档：

```python
app = w.GetActiveObject("Word.Application")
for doc in list(app.Documents):
    if doc.Saved:
        doc.Close(False)
```

## 交付前复核

导出 PDF 再逐页转图片看一遍，这是最容易发现问题的环节：

```python
d.ExportAsFixedFormat(r"C:\work\preview.pdf", 17)   # 17 = wdExportFormatPDF
```

```python
import pymupdf
pdf = pymupdf.open("preview.pdf")
for i, page in enumerate(pdf):
    page.get_pixmap(dpi=100).save("pg%d.png" % (i + 1))
```

逐页检查：截图是否清晰、比例是否正常（字没被拉扁）、图题与正文是否连贯、表格有没有换行、有没有大片空白。发现问题就回去改，不要带着问题交付。
