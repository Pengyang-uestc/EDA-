# -*- coding: utf-8 -*-
# 把课程资料的 Markdown 转成 docx(标题/表格/引用块/列表),再用 finalize_docx.py 导出 PDF,
# 方便在手机上看。只覆盖本目录几份 md 用到的语法:# 标题、| 表格 |、> 引用、- 列表、1. 列表、---、**粗体**、`代码`
# 用法: python -I md2docx.py <输入md> <输出docx>
import sys, io, re
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC, OUT = sys.argv[1], sys.argv[2]
BODY_EA, BODY_ASCII, HEAD_EA, MONO = "宋体", "Times New Roman", "微软雅黑", "Consolas"
ACCENT, MUTED = "0D9488", "17457E"

md = io.open(SRC, encoding="utf-8").read()
L = md.split("\n")

doc = docx.Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.9)

def set_style_font(style, ea, ascii_, size, bold=None, color=None):
    style.font.name = ascii_
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), ea)

normal = doc.styles["Normal"]
set_style_font(normal, BODY_EA, BODY_ASCII, 10.5, color="1E293B")
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.25
for name, size in (("Heading 1", 17), ("Heading 2", 14), ("Heading 3", 12)):
    set_style_font(doc.styles[name], HEAD_EA, HEAD_EA, size, bold=True, color=MUTED)
    doc.styles[name].paragraph_format.space_before = Pt(12 if name != "Heading 1" else 4)
    doc.styles[name].paragraph_format.space_after = Pt(5)

def add_runs(p, text, size=None, color=None):
    """按 **粗体** 与 `代码` 拆成多个 run。"""
    for tok in re.split(r"(\*\*.+?\*\*|`[^`]+`)", text):
        if not tok:
            continue
        bold = mono = False
        if tok.startswith("**") and tok.endswith("**"):
            tok, bold = tok[2:-2], True
        elif tok.startswith("`") and tok.endswith("`"):
            tok, mono = tok[1:-1], True
        r = p.add_run(tok)
        r.font.name = MONO if mono else BODY_ASCII
        r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), BODY_EA)
        if size:
            r.font.size = Pt(size)
        if bold:
            r.font.bold = True
        if mono:
            r.font.size = Pt((size or 10.5) - 0.5)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
    return p

def quote_box(p):
    """引用块:左侧竖线 + 浅底色。pBdr、shd 必须排在缩进/间距之前,所以先加它们再设段落格式。"""
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for k, v in (("w:val", "single"), ("w:sz", "18"), ("w:space", "8"), ("w:color", ACCENT)):
        left.set(qn(k), v)
    bdr.append(left)
    pPr.append(bdr)
    shd = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", "F3F7FA")):
        shd.set(qn(k), v)
    pPr.append(shd)
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.right_indent = Cm(0.2)
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.line_spacing = 1.3

def shade(cell, fill):
    el = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", fill)):
        el.set(qn(k), v)
    cell._tc.get_or_add_tcPr().append(el)

def add_table(rows):
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(rows):
        for ci in range(ncol):
            cell = t.cell(ri, ci)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.1
            add_runs(p, row[ci] if ci < len(row) else "", size=9)
            if ri == 0:
                for r in p.runs:
                    r.font.bold = True
                shade(cell, "EAF1F8")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

# 页脚页码
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
r = OxmlElement("w:r")
t = OxmlElement("w:t")
t.text = "1"
r.append(t)
fld.append(r)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp._p.append(fld)

i = 0
while i < len(L):
    line = L[i]
    s = line.strip()
    if not s or s == "---":
        i += 1
        continue
    if s.startswith("|"):                                  # 表格
        rows = []
        while i < len(L) and L[i].strip().startswith("|"):
            cells = [c.strip() for c in L[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                rows.append(cells)
            i += 1
        add_table(rows)
        continue
    m = re.match(r"^(#{1,4})\s+(.*)$", s)                  # 标题
    if m:
        h = doc.add_heading(level=len(m.group(1)))
        add_runs(h, m.group(2))
        for run in h.runs:
            run.font.name = HEAD_EA
            run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), HEAD_EA)
        i += 1
        continue
    if s.startswith(">"):                                   # 引用块:连续的 > 行合成一段,">" 空行分段
        buf = []
        while i < len(L) and L[i].strip().startswith(">"):
            piece = L[i].strip()[1:].strip()
            if piece:
                buf.append(piece)
            elif buf:
                break
            i += 1
        p = doc.add_paragraph()
        add_runs(p, "".join(buf), size=11.5, color="0F172A")
        quote_box(p)
        continue
    m = re.match(r"^(- )?(\[ \])\s+(.*)$", s)              # 复选框
    if m:
        p = doc.add_paragraph()
        add_runs(p, "□  " + m.group(3))
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        i += 1
        continue
    m = re.match(r"^(-|\d+\.)\s+(.*)$", s)                  # 列表
    if m:
        p = doc.add_paragraph()
        mark = "•  " if m.group(1) == "-" else m.group(1) + " "
        add_runs(p, mark + m.group(2))
        p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        if m.group(2).startswith("动作"):                   # 动作提示与紧随其后的口播放在一起
            p.paragraph_format.keep_with_next = True
        i += 1
        continue
    p = doc.add_paragraph()                                 # 普通段落
    add_runs(p, s)
    i += 1

doc.save(OUT)
sys.stdout.buffer.write(("saved: %s  paragraphs=%d tables=%d\n" % (OUT, len(doc.paragraphs), len(doc.tables))).encode("utf-8"))
