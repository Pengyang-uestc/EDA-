# -*- coding: utf-8 -*-
# 基于官方《进阶式挑战性综合项目I总结报告模版.docx》填充内容,保留其样式/目录域
# 用法: python -I build_report.py
import copy, re, io, os
import docx
from docx.text.paragraph import Paragraph
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "summary_template.docx")
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))          # 仓库根目录
# 学校的总结报告模板不入库:把官方模板另存为 summary_template.docx 放在本目录
MD = os.path.join(REPO, "docs", "课程资料", "综设总结报告-初稿.md")
OUT = os.path.join(REPO, "docs", "课程资料", "综设总结报告-初稿.docx")  # 直接产出仓库成品
DIAG = os.path.join(REPO, "docs", "images", "diagrams")
SHOT = os.path.join(REPO, "docs", "images", "screenshots")

md = io.open(MD, encoding="utf-8").read()

def blocks_between(start_pat, end_pats):
    """取 start_pat 标题行之后、到任一 end_pat 标题之前的正文块。
    返回 list: ('p',text) 或 ('table',rows)。跳过分隔线/引用说明/斜体提示。"""
    lines = md.split("\n")
    s = e = None
    for i, l in enumerate(lines):
        if re.match(start_pat, l.strip()):
            s = i + 1
        elif s is not None and any(re.match(p, l.strip()) for p in end_pats):
            e = i
            break
    if s is None:
        return []
    if e is None:
        e = len(lines)
    out = []
    i = s
    while i < e:
        raw = lines[i]
        t = raw.strip()
        if not t or t == "---" or t.startswith(">"):
            i += 1
            continue
        if t.startswith("|"):  # 表格
            rows = []
            while i < e and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                out.append(("table", rows))
            continue
        # 跳过斜体提示行:整行被 * 包裹的括号提示,两种括号写法都算
        if (t.startswith("*（") and t.endswith("）*")) or (t.startswith("（*") and t.endswith("*）")):
            i += 1
            continue
        # 去掉行内 markdown 强调
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
        clean = re.sub(r"`(.+?)`", r"\1", clean)
        out.append(("p", clean))
        i += 1
    return out

def clean_inline(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    return re.sub(r"`(.+?)`", r"\1", t)

# ---- 解析各部分 ----
sec = {}
sec["abstract"] = [b[1] for b in blocks_between(r"^##\s*摘", [r"^\*\*关键词", r"^##\s"]) if b[0] == "p"]
kw_line = ""
m = re.search(r"\*\*关键词\*\*：(.+)", md)
if m:
    kw_line = "关键词：" + m.group(1).strip()
sec["1.1"] = blocks_between(r"^###\s*1\.1", [r"^###\s*1\.2", r"^###\s*1\.3", r"^##\s"])
sec["1.2"] = blocks_between(r"^###\s*1\.2", [r"^###\s*1\.3", r"^##\s"])
sec["1.3"] = blocks_between(r"^###\s*1\.3", [r"^##\s*第二章", r"^##\s"])
sec["2.1"] = blocks_between(r"^###\s*2\.1", [r"^###\s*2\.2", r"^##\s"])
sec["2.2"] = blocks_between(r"^###\s*2\.2", [r"^##\s"])
sec["ch3"] = blocks_between(r"^##\s*第三章", [r"^##\s*第四章", r"^##\s"])
sec["ch4"] = blocks_between(r"^##\s*第四章", [r"^##\s*参考文献", r"^##\s"])
sec["refs"] = [b[1] for b in blocks_between(r"^##\s*参考文献", [r"^##\s*致", r"^##\s"]) if b[0] == "p"]
sec["thanks"] = [b[1] for b in blocks_between(r"^##\s*致", [r"^##\s"]) if b[0] == "p"]

# ---- 打开模板 ----
doc = docx.Document(TPL)
paras = doc.paragraphs

def set_text(p, text):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    if text:
        p.add_run(text)

def delete_p(p):
    # 被删段落若自带分节符,先转移到前一段,避免整节丢失分页
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    pPr = p._p.pPr
    if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
        sect = pPr.find(qn("w:sectPr"))
        pPr.remove(sect)
        prev = p._p.getprevious()
        if prev is not None and prev.tag == qn("w:p"):
            if prev.find(qn("w:pPr")) is None:
                prev.insert(0, OxmlElement("w:pPr"))
            prev.find(qn("w:pPr")).append(sect)
    p._p.getparent().remove(p._p)

def set_table_borders(tbl):
    """给表格加单线边框(官方模板无 Table Grid 样式,手动写 tblBorders)。"""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)

def style_table(tbl, header):
    """表格文字与正文同字体、字号小一号;按内容多少分配列宽,表头加粗。"""
    from docx.oxml.ns import qn
    from docx.shared import Pt
    ref = paras[27].style
    rpr = ref.element.find(qn("w:rPr"))
    rf = rpr.find(qn("w:rFonts")) if rpr is not None else None
    ea = (rf.get(qn("w:eastAsia")) if rf is not None else None) or "宋体"
    asc = (rf.get(qn("w:ascii")) if rf is not None else None) or "Times New Roman"
    sz = ref.font.size.pt if ref.font.size else 12
    tsz = Pt(sz - 1.5 if sz >= 12 else sz)
    sec = doc.sections[-1]
    avail = sec.page_width - sec.left_margin - sec.right_margin
    n = len(header)
    weights = [13, 28, 24, 24, 11] if (n == 5 and "结论" in header) else [100 // n] * n
    tbl.autofit = False
    for ci in range(n):
        w = int(avail * weights[ci] / sum(weights))
        for cell in tbl.columns[ci].cells:
            cell.width = w
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    for ri, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))            # 单元格内容不在行内跨页
        if ri == 0:
            # 表头行跨页时重复
            th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(1.5)
                p.paragraph_format.space_after = Pt(1.5)
                for r in p.runs:
                    r.font.size = tsz
                    r.font.name = asc
                    r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), ea)
                    if ri == 0:
                        r.font.bold = True

def add_image_after(anchor, imgpath, width_in, caption):
    """在 anchor 段后插入居中图片 + 图题段落,返回新的锚点(图题段)。"""
    newp = copy.deepcopy(anchor._p)
    anchor._p.addnext(newp)
    pimg = Paragraph(newp, anchor._parent)
    set_text(pimg, "")
    pimg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pimg.paragraph_format.line_spacing = 1.0   # 防止正文样式固定行距把图片裁成一条
    run = pimg.add_run()
    run.add_picture(imgpath, width=Inches(width_in))
    newp2 = copy.deepcopy(anchor._p)
    pimg._p.addnext(newp2)
    pcap = Paragraph(newp2, anchor._parent)
    set_text(pcap, caption)
    pcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return pcap

def fill(idx, blocks):
    """把 blocks(段落/表格)填到模板段落 idx 处,保留样式;额外块在后续插入。"""
    anchor = paras[idx]
    # 模板里章末段落自带分节符:深拷贝会把它复制成多份,先摘下,填完再挂回本节最后一段
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    _pPr = anchor._p.pPr
    _sect = _pPr.find(qn("w:sectPr")) if _pPr is not None else None
    if _sect is not None:
        _pPr.remove(_sect)
    first_text_done = False
    table_queue = []
    for kind, val in blocks:
        if kind == "p":
            if not first_text_done:
                set_text(anchor, val)
                first_text_done = True
            else:
                newp = copy.deepcopy(anchor._p)
                anchor._p.addnext(newp)
                np = Paragraph(newp, anchor._parent)
                set_text(np, val)
                anchor = np
        elif kind == "table":
            rows = val
            ncol = max(len(r) for r in rows)
            tbl = doc.add_table(rows=len(rows), cols=ncol)
            set_table_borders(tbl)
            for ri, row in enumerate(rows):
                for ci in range(ncol):
                    cell = tbl.cell(ri, ci)
                    cell.text = clean_inline(row[ci]) if ci < len(row) else ""
            style_table(tbl, rows[0])
            anchor.paragraph_format.keep_with_next = True   # 表题/引导句与表格同页
            anchor._p.addnext(tbl._tbl)
            # 表后补一个空段落作为新锚点,避免后续内容粘进表格(它拷贝自上一段,必须清空文字)
            newp = copy.deepcopy(anchor._p)
            tbl._tbl.addnext(newp)
            anchor = Paragraph(newp, anchor._parent)
            set_text(anchor, "")
            anchor.alignment = WD_ALIGN_PARAGRAPH.LEFT     # 不继承上一段的对齐方式
            _rpr = OxmlElement("w:rPr")                    # 表后空段落用小字号,减少空白
            _sz = OxmlElement("w:sz"); _sz.set(qn("w:val"), "10"); _rpr.append(_sz)
            anchor._p.get_or_add_pPr().append(_rpr)
            first_text_done = True
        elif kind == "img":
            # val = (图片路径, 宽度英寸, 图题)
            anchor = add_image_after(anchor, val[0], val[1], val[2])
            first_text_done = True
    if _sect is not None:
        # 分节符归位到本节最后一段
        if anchor._p.pPr is None:
            anchor._p.get_or_add_pPr()
        anchor._p.pPr.append(_sect)

# 摘要正文(段1,2):填第一段,删第二段
fill(1, [("p", t) for t in sec["abstract"]])
delete_p(paras[2])
# 关键词
set_text(paras[4], kw_line)
# 各章正文占位
def img(name, w, cap, folder=DIAG):
    return ("img", (os.path.join(folder, name), w, cap))

# 1.1 需求建模:用例图 + 状态图
sec["1.1"] += [
    img("use_case.png", 5.0, "图1-1  系统用例图"),
    img("state_diagram.png", 5.2, "图1-2  编辑文档状态迁移图"),
]
# 1.3 实施方案:数据流图 + 类图 + 模块图
sec["1.3"] += [
    img("data_flow.png", 5.6, "图1-3  系统数据流图"),
    img("class_diagram.png", 5.6, "图1-4  核心类图"),
    img("module_diagram.png", 5.0, "图1-5  系统模块架构图"),
]
# 第三章:关键运行截图
sec["ch3"] += [
    img("演示参考-框选两个元件.png", 5.5, "图3-1  主界面与元件选择(元件库/画布/属性表)", SHOT),
    img("演示参考-仿真真值表.png", 5.5, "图3-2  组合逻辑仿真(点开关实时重算、导线电位着色)", SHOT),
    img("仿真波形-F7.png", 5.5, "图3-3  时序仿真波形窗口(F7)", SHOT),
    img("gEDA自动布线-全加器.png", 5.5, "图3-4  gEDA 导出经 pcb-rnd 自动布线结果", SHOT),
    img("routed_board_top.png", 5.0, "图3-5  KiCad PCB 布线顶视图(DRC 0 错误)", SHOT),
]
# 第四章:四人真实贡献段
sec["ch4"] += [
    ("p", "丰鹏扬（A，组长，界面与元件库）：负责软件整体界面框架与交互入口的实现。"
          "搭建主窗口的菜单栏、工具栏、元件库树、绘图区、属性表与状态栏布局，使常用功能均有清晰入口；"
          "实现菜单与工具栏的事件绑定，包括新建/打开/保存工程、导出 KiCad 原理图、导出 gEDA 网表与初始布局、"
          "以及仿真波形窗口（F7）等全部功能入口；实现元件属性表与画布选择状态的联动显示（元件类型、坐标、"
          "开关状态、真值表与仿真输出）；完成自定义元件的新建、编辑、删除对话框及其重名与输入合法性检查；"
          "负责未保存提醒与用户操作反馈，将文件异常、非法连线、仿真期间只读限制等信息明确提示给使用者。"
          "协作方面，与画布模块对接选择与提示回调接口，与仿真模块联合验证交互流程。"
          "一次典型排查：仿真波形窗口一度点击菜单无响应，经定位为菜单事件处理器未完成绑定，补齐绑定后窗口正常打开，"
          "并据此完善了菜单功能的自检。"),
    ("p", "郑晨曦（B，绘图与编辑）：负责原理图画布的图形渲染与全部编辑交互。"
          "维护元件与连线在画布上的表示，绘制逻辑门、开关、指示灯、引脚与选择高亮；"
          "实现网格显示与吸附、多拐点直角连线的预览与完成/取消处理；"
          "实现元件选择、框选、整组移动、复制粘贴与连线复制，支持连线单独选中与删除；"
          "维护撤销/重做栈与未保存状态，并将自定义元件库变更纳入统一的文档状态管理；"
          "采用双缓冲与静态画布缓存减少重绘闪烁，实现滚轮缩放、中键平移与视图复位。"
          "协作方面，与文件模块统一连接数据与校验入口，与界面模块对接画布刷新。"
          "一次典型排查：仿真波形窗口出现不重绘与跳变沿显示错位，配合仿真模块逐像素核对波形轨迹，"
          "定位并修复了绘制事件绑定、遮挡面板与方波跳变沿绘制逻辑三处缺陷，使波形正确呈现电平跳变。"),
    ("p", "王际超（C，文件与互操作）：负责工程持久化与标准文件格式对接，是任务5（gEDA 对接）的主要实现者。"
          "实现结构化 JSON 工程存档与重新打开，并对文件做结构化校验以拒绝损坏数据；"
          "实现连接合法性规则与电气网表的构建；实现 KiCad 原理图与网表导出；"
          "重点完成 gEDA 网表与初始 PCB 布局导出——按真实 gEDA pcb 工具的样例文件逐字段逆向对齐格式、"
          "坐标量级与 DIP14/SIP2 封装模板，并按标准自动补全 Vcc/GND 功率网络。"
          "一次典型排查：导出文件在 pcb-rnd 中自动布线一度报 \"rats nest is stale\" 中止，"
          "经系统性复测定位到并非工具缺陷、而是布线脚本漏了先生成飞线（AddRats）这一步；"
          "补齐后我方导出文件与老师参考文件均能被 pcb-rnd 正常加载并实现全部网络自动布线、导出 Gerber，"
          "纠正了此前的误判，形成可复现的验证脚本。"),
    ("p", "杨谨淳（D，仿真、测试与集成）：负责组合逻辑仿真内核、自动化测试体系与构建集成。"
          "实现组合逻辑的按需求值仿真（记忆化递归求值，等价于按拓扑序求值）与点选开关的实时重算，按节点电位对导线着色以直观呈现信号流向；"
          "搭建三套自动化测试套件（仿真逻辑、模块单元、画布交互渲染）共 227 项检查，"
          "覆盖半加器/全加器真值表、网表模型、工程存档往返、波形渲染等关键路径，并作为每次提交的回归门禁；"
          "维护 CMake 与批处理构建脚本，产出可运行的演示版本并完成发布验证。"
          "一次典型排查：自动化测试发现新建工程后元件放置失败、波形窗口崩溃，"
          "定位为文档只读标志在新建工程时未被复位（状态跨模块泄漏），修复后补入回归测试防止复发。"
          "协作方面，与界面、画布、文件三个模块联合排查跨模块故障并汇总测试与版本证据。"),
]

fill(27, sec["1.1"])
fill(29, sec["1.2"])
fill(31, sec["1.3"])
fill(35, sec["2.1"])
fill(37, sec["2.2"])
fill(40, sec["ch3"])
fill(42, sec["ch4"])
# 参考文献:填段44,删段45
fill(44, [("p", re.sub(r"^\[\d+\]\s*", "", t)) for t in sec["refs"]])   # 模板段落自带自动编号,去掉文本里的序号
delete_p(paras[45])
# 致谢
fill(48, [("p", t) for t in sec["thanks"]])

# 删除模板说明行(原 21-24: 说明/4000字/扩展/双面打印) —— 用文本匹配更稳
kill = ("说明:", "报告要求4000字以上", "本模板仅为基本参考", "报告正文必须双面打印")
for p in list(doc.paragraphs):
    if any(k in p.text for k in kill):
        delete_p(p)

# 中文排版:成对的英文直引号换成弯引号(全文段落与表格,每个 run 都是单段文本)
def _smart(s):
    return re.sub(r'"([^"]*)"', "“\\1”", s)
def _all_paragraphs(parent):
    for p in parent.paragraphs:
        yield p
    for t in parent.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    yield p
for _p in _all_paragraphs(doc):
    for _r in _p.runs:
        if '"' in _r.text:
            _r.text = _smart(_r.text)

# “目 录”标题本身不进目录:Word 会丢弃标题段落上的大纲级别覆盖,
# 所以给它换一个外观与 Heading 1 相同、但不属于标题样式的自定义样式
from docx.oxml.ns import qn as _qn
from docx.enum.style import WD_STYLE_TYPE
_h1 = doc.styles["Heading 1"]
if "目录标题" not in [s.name for s in doc.styles]:
    _ns = doc.styles.add_style("目录标题", WD_STYLE_TYPE.PARAGRAPH)
    _ns.base_style = doc.styles["Normal"]
    for _tag in ("w:pPr", "w:rPr"):
        _el = _h1.element.find(_qn(_tag))
        if _el is not None:
            _ns.element.append(copy.deepcopy(_el))
    for _ol in _ns.element.iter(_qn("w:outlineLvl")):
        _ol.getparent().remove(_ol)
for p in doc.paragraphs:
    if p.text.strip() in ("目 录", "目录"):
        p._p.find(_qn("w:pPr")).find(_qn("w:pStyle")).set(_qn("w:val"), doc.styles["目录标题"].style_id)
        break

doc.save(OUT)
print("saved:", OUT)
print("段落数:", len(doc.paragraphs), " 表格数:", len(doc.tables), " 分节数:", len(doc.sections))
