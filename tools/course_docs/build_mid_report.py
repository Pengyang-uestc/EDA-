# -*- coding: utf-8 -*-
# 基于《进阶式挑战性综合项目I中期报告模版.docx》生成中期报告 docx(含封面填写)
# 用法: python -I build_mid_report.py <模板docx> <正文md> <输出docx> <插图目录>
# 说明:模板里章末段落自带分节符,填充时先摘下、填完挂回本节最后一段,避免被复制成多份
#      正文 md 里用 ![图题](文件名) 指定插图,图片放在插图目录
import sys, io, copy, re, os
import docx
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.shared import Inches, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

TPL, MD, OUT, IMGDIR = sys.argv[1:5]
md = io.open(MD, encoding="utf-8").read()

# ---------- 封面填写内容 ----------
COVER = [
    ("课程名称：", "工业软件创新训练I：工业软件创新创业"),
    ("课题名称：", "电路原理图编辑器设计与实现"),
    ("指导教师：", "何中海"),
    ("所在系别：", "信息与软件工程学院"),   # 该专业方向下不设系,填学院全称
    ("执行学期：", "2026-2027-1"),
]
PAD = {"课程名称：": 0, "课题名称：": 4, "指导教师：": 14, "执行学期：": 12, "所在系别：": 8}   # 值后补的全角空格数,
#   补到同一条长度(课程名称按任务书原文有 17 个字宽,比模板原来的线长;其余四条按它补齐)
HALF = {"课程名称：": 0, "课题名称：": 1, "指导教师：": 1, "执行学期：": 1, "所在系别：": 1}   # 值后再补的半角空格数,微调用
STUDENTS = [("2025091601011", "丰鹏扬"), ("2025091601016", "郑晨曦"),
            ("2025091601005", "王际超"), ("2025091601003", "杨谨淳")]

# ---------- 解析正文 md ----------
CN = "一二三四五六七八九十"
def parse():
    sec = {k: [] for k in ("1.1", "1.2", "1.3", "2.1", "2.2", "ch3", "refs")}
    cur = None
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        t = lines[i].strip()
        m2 = re.match(r"^##\s+(\d\.\d)", t)
        if m2:
            cur = m2.group(1); i += 1; continue
        if re.match(r"^#\s+第三章", t):
            cur = "ch3"; i += 1; continue
        if re.match(r"^#\s+参考文献", t):
            cur = "refs"; i += 1; continue
        if t.startswith("# "):          # 其他一级标题(第一章/第二章)模板已有
            i += 1; continue
        if not t or t.startswith("统计："):
            i += 1; continue
        mi = re.match(r"^!\[(.+?)\]\((.+?)\)", t)     # 正文里的插图:![图题](文件名),图片在插图目录
        if mi:
            sec[cur].append(("img", (os.path.join(IMGDIR, mi.group(2)), IMG_W.get(mi.group(2), 5.2), mi.group(1))))
            i += 1; continue
        if t.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            sec[cur].append(("table", rows)); continue
        if t.startswith("### "):
            m3 = re.match(r"###\s+\d+\.\d+\.(\d+)\s+(.+)", t)
            sec[cur].append(("h", "（%s）%s" % (CN[int(m3.group(1)) - 1], m3.group(2)) if m3 else t[4:]))
            i += 1; continue
        if re.match(r"^表\s*\d", t):
            sec[cur].append(("cap", t)); i += 1; continue
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
        clean = re.sub(r"`(.+?)`", r"\1", clean)
        sec[cur].append(("p", clean)); i += 1
    return sec
# 各插图的显示宽度(英寸);图片取自项目组《软件工程与实践大作业》报告的图源,其中用例图取 12 月 10 日修订版
# (其余四张保留 11 月 5 日版:修订版类图、流程图文字太小,缩到版心宽度后印不清,内容也没有变化)
IMG_W = {"usecases.png": 5.6, "activity.png": 4.9, "packages.png": 5.8, "classes.png": 5.4, "wire_flow.png": 4.3}
sec = parse()

# ---------- 打开模板 ----------
doc = docx.Document(TPL)
paras = doc.paragraphs

def set_text(p, text):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    if text:
        p.add_run(text)

def delete_p(p):
    pPr = p._p.pPr
    if pPr is not None and pPr.find(qn("w:sectPr")) is not None:   # 带分节符的段落不删
        return False
    p._p.getparent().remove(p._p)
    return True

def set_table_borders(tbl):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4"); el.set(qn("w:color"), "000000")
        borders.append(el)
    tbl._tbl.tblPr.append(borders)

def style_table(tbl, header):
    ref = paras[21].style
    rpr = ref.element.find(qn("w:rPr"))
    rf = rpr.find(qn("w:rFonts")) if rpr is not None else None
    ea = (rf.get(qn("w:eastAsia")) if rf is not None else None) or "宋体"
    asc = (rf.get(qn("w:ascii")) if rf is not None else None) or "Times New Roman"
    sz = ref.font.size.pt if ref.font.size else 12
    tsz = Pt(sz - 1.5 if sz >= 12 else sz)
    s = doc.sections[-1]
    avail = s.page_width - s.left_margin - s.right_margin
    n = len(header)
    weights = [13, 28, 24, 24, 11] if (n == 5 and "结论" in header) else [100 // n] * n
    tbl.autofit = False
    for ci in range(n):
        w = int(avail * weights[ci] / sum(weights))
        for cell in tbl.columns[ci].cells:
            cell.width = w
    for ri, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if ri == 0:
            th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(1.5)
                p.paragraph_format.space_after = Pt(1.5)
                for r in p.runs:
                    r.font.size = tsz; r.font.name = asc
                    r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), ea)
                    if ri == 0:
                        r.font.bold = True

def add_image_after(anchor, imgpath, width_in, caption):
    newp = copy.deepcopy(anchor._p); anchor._p.addnext(newp)
    pimg = Paragraph(newp, anchor._parent); set_text(pimg, "")
    pimg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pimg.paragraph_format.line_spacing = 1.0      # 正文样式是固定行距,不覆盖会把图片裁成一条
    pimg.paragraph_format.keep_with_next = True   # 图与图题同页
    pimg.add_run().add_picture(imgpath, width=Inches(width_in))
    newp2 = copy.deepcopy(anchor._p); pimg._p.addnext(newp2)
    pcap = Paragraph(newp2, anchor._parent); set_text(pcap, caption)
    pcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return pcap

def new_para_like(anchor, text, bold=False, center=False):
    newp = copy.deepcopy(anchor._p); anchor._p.addnext(newp)
    np = Paragraph(newp, anchor._parent); set_text(np, text)
    if bold:
        for r in np.runs: r.font.bold = True
    np.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    return np

def fill(idx, blocks):
    anchor = paras[idx]
    pPr = anchor._p.pPr
    sect = pPr.find(qn("w:sectPr")) if pPr is not None else None
    if sect is not None:
        pPr.remove(sect)
    first = False
    for kind, val in blocks:
        if kind in ("p", "h", "cap"):
            if not first:
                set_text(anchor, val); first = True
                if kind == "h":
                    for r in anchor.runs: r.font.bold = True
                    anchor.paragraph_format.keep_with_next = True       # 小标题与后文同页
                if kind == "cap":
                    anchor.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    anchor.paragraph_format.keep_with_next = True       # 表题与表格同页
            else:
                anchor = new_para_like(anchor, val, bold=(kind == "h"), center=(kind == "cap"))
                if kind in ("h", "cap"):
                    anchor.paragraph_format.keep_with_next = True
        elif kind == "table":
            ncol = max(len(r) for r in val)
            tbl = doc.add_table(rows=len(val), cols=ncol); set_table_borders(tbl)
            for ri, row in enumerate(val):
                for ci in range(ncol):
                    tbl.cell(ri, ci).text = row[ci] if ci < len(row) else ""
            style_table(tbl, val[0])
            anchor.paragraph_format.keep_with_next = True
            anchor._p.addnext(tbl._tbl)
            newp = copy.deepcopy(anchor._p); tbl._tbl.addnext(newp)
            anchor = Paragraph(newp, anchor._parent); set_text(anchor, "")
            anchor.alignment = WD_ALIGN_PARAGRAPH.LEFT     # 不继承表题的居中
            rpr = OxmlElement("w:rPr"); sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "10"); rpr.append(sz)
            anchor._p.get_or_add_pPr().append(rpr)
            first = True
        elif kind == "img":
            anchor = add_image_after(anchor, val[0], val[1], val[2]); first = True
    if sect is not None:
        if anchor._p.pPr is None:
            anchor._p.get_or_add_pPr()
        anchor._p.pPr.append(sect)

fill(21, sec["1.1"]); fill(23, sec["1.2"]); fill(25, sec["1.3"])
fill(28, sec["2.1"]); fill(30, sec["2.2"]); fill(32, sec["ch3"])

# 各节标题是模板段落:与后文同页,避免标题孤零零落在页底
for idx in (21, 23, 25, 28, 30, 32):
    prev = paras[idx]._p.getprevious()
    if prev is not None and prev.tag == qn("w:p"):
        Paragraph(prev, paras[idx]._parent).paragraph_format.keep_with_next = True
fill(34, [("p", re.sub(r"^\[\d+\]\s*", "", t)) for kind, t in sec["refs"] if kind == "p"])   # 模板段落自带自动编号,去掉文本里的序号

# 删除模板说明行与第二条示例文献(带分节符的空段落保留)
kill = ("说明:", "报告要求2000字以上", "本模板仅为基本参考", "报告正文必须双面打印")
for p in list(doc.paragraphs):
    if any(k in p.text for k in kill):
        delete_p(p)
# 模板遗留的示例文献(第二条,第一条所在段落已被填成 [1])
for p in list(doc.paragraphs):
    if "勘探地球物理进展" in p.text or "小波导引" in p.text:
        delete_p(p)

# ---------- 封面填写(文本框内容有 Choice/Fallback 两份,逐份填写) ----------
def fill_cover():
    cover = list(doc.element.body.iterchildren())[0]
    n = 0
    for para in list(cover.iter(qn("w:p"))):
        txt = "".join(x.text or "" for x in para.iter(qn("w:t")))
        for label, value in COVER:
            if not value or not txt.startswith(label):
                continue
            runs = [r for r in para.findall(qn("w:r"))]
            under = [r for r in runs if r.find(qn("w:rPr")) is not None
                     and r.find(qn("w:rPr")).find(qn("w:u")) is not None]
            if under:
                # 模板用一串带下划线的制表符画线:去掉制表符 run,把值写进带下划线的文本 run,
                # 值后补全角空格把下划线补到原来的长度
                text_runs = [r for r in under if r.find(qn("w:t")) is not None]
                t = text_runs[0].find(qn("w:t"))
                t.text = " %s %s%s" % (value, "　" * PAD.get(label, 0), " " * HALF.get(label, 0))
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
                for r in under:
                    if r.find(qn("w:t")) is None:
                        r.getparent().remove(r)
                for r in text_runs[1:]:
                    r.getparent().remove(r)
                n += 1
    for tbl in list(cover.iter(qn("w:tbl"))):
        rows = tbl.findall(qn("w:tr"))
        ref_rpr = None
        for r in rows[1].findall(qn("w:tc"))[0].iter(qn("w:r")):
            ref_rpr = r.find(qn("w:rPr")); break
        for (sid, name), tr in zip(STUDENTS, rows[1:1 + len(STUDENTS)]):
            tcs = tr.findall(qn("w:tc"))
            for tc, val in zip(tcs[1:3], (sid, name)):
                for p in tc.findall(qn("w:p")):
                    for old in p.findall(qn("w:r")):
                        p.remove(old)
                    r = OxmlElement("w:r")
                    if ref_rpr is not None:
                        r.append(copy.deepcopy(ref_rpr))
                    t = OxmlElement("w:t"); t.text = val; r.append(t); p.append(r)
                    break
    return n
n_cov = fill_cover()

# ---------- 直引号转弯引号;“目 录”不进目录 ----------
def _smart(s):
    return re.sub(r'"([^"]*)"', "“\\1”", s)
def _all(parent):
    for p in parent.paragraphs:
        yield p
    for t in parent.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p
for p in _all(doc):
    for r in p.runs:
        if '"' in r.text:
            r.text = _smart(r.text)

# 图号、表号、日期里的连字符换成“不换行连字符”:普通连字符允许在行尾断开,
# 会把“图1-1”拆成“图1-”和“1)”两行
_NB = re.compile(r"(?<=\d)-(?=\d)")
_WJ = re.compile(r"(图)(?=\d)")          # “图”与图号之间不允许断行(零宽不断行符 U+FEFF,Word 认它)
_NBSP = re.compile(r"(表) (?=\d)")       # “表 1-1”里的空格换成不换行空格
_n_nb = 0
for p in _all(doc):
    for r in p.runs:
        txt = _NBSP.sub("\\1\u00a0", _WJ.sub("\\1\ufeff", r.text))
        if txt == r.text:
            continue
        parts = _NB.split(txt)
        for child in list(r._r):
            if child.tag != qn("w:rPr"):
                r._r.remove(child)
        for i, part in enumerate(parts):
            if i:
                r._r.append(OxmlElement("w:noBreakHyphen"))
                _n_nb += 1
            if part:
                t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = part; r._r.append(t)
print("不换行连字符:", _n_nb)

h1 = doc.styles["Heading 1"]
for p in doc.paragraphs:
    if p.text.strip() in ("目 录", "目录") and p.style.name.startswith("Heading"):
        ns = doc.styles.add_style("目录标题", WD_STYLE_TYPE.PARAGRAPH)
        ns.base_style = doc.styles["Normal"]
        for tag in ("w:pPr", "w:rPr"):
            el = h1.element.find(qn(tag))
            if el is not None:
                ns.element.append(copy.deepcopy(el))
        for ol in ns.element.iter(qn("w:outlineLvl")):
            ol.getparent().remove(ol)
        p._p.find(qn("w:pPr")).find(qn("w:pStyle")).set(qn("w:val"), ns.style_id)
        break

doc.save(OUT)
import re as _re
body = "\n".join(b[1] for k in sec for b in sec[k] if b[0] == "p")
print("saved:", OUT)
print("段落", len(doc.paragraphs), "表格", len(doc.tables), "分节", len(doc.sections), "封面填写栏位", n_cov,
      "正文汉字", len(_re.findall(r"[\u4e00-\u9fff]", body)))
for k in sec:
    print("  %s: %d 块" % (k, len(sec[k])))
