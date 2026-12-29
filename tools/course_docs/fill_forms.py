# -*- coding: utf-8 -*-
# 预填官方《中期考核表》《成绩考核表》中由学生填写的部分
#   课题名称/指导教师/执行学期/所在系别/成员学号姓名/各人承担的主要工作/组内贡献互评分
#   汇总表的分项与总分、评语、签名一律不填(填表说明:分项和总分由指导教师填写)
# 用法: python -I fill_forms.py <模板目录> <输出目录>
import sys, os, io, copy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TPL, OUT = sys.argv[1], sys.argv[2]
XS = "{http://www.w3.org/XML/1998/namespace}space"

TITLE = "电路原理图编辑器设计与实现"
TEACHER = "何中海"
TERM = "2026-2027-1"
COLLEGE = "信息与软件工程学院"      # 该专业方向下不设系,"所在系别"填学院全称
MEMBERS = [("2025091601011", "丰鹏扬"), ("2025091601016", "郑晨曦"),
           ("2025091601005", "王际超"), ("2025091601003", "杨谨淳")]
# 每条控制在一行以内(不超过 15 个汉字宽):互评表每人一行,写长了会把行撑高,整张表从 3 页溢成 4 页
WORK = {
    "丰鹏扬": "界面与元件库、属性表、自定义元件",
    "郑晨曦": "画布渲染、连线、编辑与撤销重做",
    "王际超": "文件存档、网表、KiCad 与 gEDA 导出",
    "杨谨淳": "仿真引擎、227 项自动化测试",
}
# 组内贡献互评分(10 分/人):按 12 月 10 日确认的意见四人都是 10 分,与软工报告的贡献分一致
SCORES = {"丰鹏扬": "10", "郑晨曦": "10", "王际超": "10", "杨谨淳": "10"}

def tcs(tr):
    return tr.findall(qn("w:tc"))

def tc_text(tc):
    return "".join(t.text or "" for t in tc.iter(qn("w:t"))).strip()

def first_rpr(el):
    for r in el.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is not None:
            return rpr
    return None

def like(el):
    """照抄 el 里第一个 run 的字体设置,但去掉加粗——填写内容用与表头一致的字体、常规字重。"""
    rpr = first_rpr(el)
    if rpr is None:
        return None
    rpr = copy.deepcopy(rpr)
    for tag in ("w:b", "w:bCs"):
        for e in rpr.findall(qn(tag)):
            rpr.remove(e)
    return rpr

def set_tc(tc, value, rpr, center=False):
    p = tc.find(qn("w:p"))
    for r in p.findall(qn("w:r")):
        p.remove(r)
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    for k, line in enumerate(value.split("\n")):      # 值里带换行时手动折行(窄格子里让两行长短均衡)
        if k:
            r.append(OxmlElement("w:br"))
        t = OxmlElement("w:t"); t.text = line; t.set(XS, "preserve"); r.append(t)
    p.append(r)
    if "\n" in value or center:
        pPr = p.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr"); p.insert(0, pPr)
        jc = pPr.find(qn("w:jc"))
        if jc is None:
            jc = OxmlElement("w:jc")
            mark = pPr.find(qn("w:rPr"))
            if mark is not None:
                mark.addprevious(jc)
            else:
                pPr.append(jc)
        jc.set(qn("w:val"), "center")

def fill_label(tbl, label, value):
    """在文本以 label 开头的单元格之后的那一格写入 value。"""
    for tr in tbl.findall(qn("w:tr")):
        cs = tcs(tr)
        for i, tc in enumerate(cs):
            if tc_text(tc).startswith(label) and i + 1 < len(cs):
                set_tc(cs[i + 1], value, like(tc))
                return True
    return False

def fill_form(path, out):
    d = docx.Document(path)
    done = []
    for _t in d.tables:
        tbl = _t._tbl          # 后面按原始 XML 遍历行与单元格
        for label, val in (("课题名称", TITLE), ("指导教师", TEACHER), ("执行学期", TERM),
                           ("所在系别", COLLEGE[:5] + "\n" + COLLEGE[5:])):   # 窄格子放不下一行,手动折成两行并居中
            if fill_label(tbl, label, val):
                done.append(label)
        # 带“1（组长）”序号的学生表:依次填 2/3 号格
        rows = tbl.findall(qn("w:tr"))
        k = 0
        for tr in rows:
            cs = tcs(tr)
            if k < len(MEMBERS) and cs and tc_text(cs[0]) in ("1（组长）", "1(组长)", "1", "2", "3", "4") and len(cs) == 3:
                rpr = like(cs[0])
                set_tc(cs[1], MEMBERS[k][0], rpr); set_tc(cs[2], MEMBERS[k][1], rpr)
                k += 1
        # 成绩考核表:汇总表(7 格空行)填学号姓名;互评表(4 格空行)填学号姓名、承担的主要工作与互评分
        hdr = hdr_score = None
        for tr in rows:
            cs = tcs(tr)
            texts = [tc_text(c) for c in cs]
            if "承担的主要工作" in texts:
                hdr = cs[2]
                hdr_score = cs[3] if len(cs) > 3 else None
        k7 = k4 = 0
        for tr in rows:
            cs = tcs(tr)
            if not cs or any(tc_text(c) for c in cs):
                continue
            if len(cs) == 7 and k7 < len(MEMBERS):
                set_tc(cs[0], MEMBERS[k7][0], first_rpr(cs[0])); set_tc(cs[1], MEMBERS[k7][1], first_rpr(cs[1])); k7 += 1
            elif len(cs) == 4 and k4 < len(MEMBERS):
                rpr = like(hdr) if hdr is not None else None
                set_tc(cs[0], MEMBERS[k4][0], rpr); set_tc(cs[1], MEMBERS[k4][1], rpr)
                set_tc(cs[2], WORK[MEMBERS[k4][1]], rpr)
                if len(cs) > 3 and SCORES.get(MEMBERS[k4][1]) and hdr_score is not None:
                    set_tc(cs[3], SCORES[MEMBERS[k4][1]], like(hdr_score), center=True)
                k4 += 1
        if k:
            done.append("成员表%d行" % k)
        if k7 or k4:
            done.append("汇总表%d行/互评表%d行" % (k7, k4))
    d.save(out)
    return done

os.makedirs(OUT, exist_ok=True)
for name in ("进阶式挑战性综合项目I中期考核表.docx", "进阶式挑战性综合项目I成绩考核表.docx"):
    out = os.path.join(OUT, name.replace(".docx", "(预填).docx"))
    print(os.path.basename(out), "<-", fill_form(os.path.join(TPL, name), out))
