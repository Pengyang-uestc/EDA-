# -*- coding: utf-8 -*-
# 预填《汇总材料总封面》(装订顺序的第一页,即硬质封面的填写内容)里已知的信息
#   课程名称 / 课题名称 / 学期 / 指导教师 / 四位成员的学号姓名 / 所在系别(该专业方向下不设系,填学院全称)
# 用法: python -I fill_cover.py <模板docx> <输出docx>
import sys, re, copy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TPL, OUT = sys.argv[1], sys.argv[2]
XS = "{http://www.w3.org/XML/1998/namespace}space"
VALUES = {"课程名称": "工业软件创新训练I：工业软件创新创业", "课题名称": "电路原理图编辑器设计与实现",
          "指导教师": "何中海", "学期": "2026-2027-1", "所在系别": "信息与软件工程学院"}
PAD = {"课程名称": 0, "课题名称": 4, "指导教师": 14, "学期": 12, "所在系别": 8}      # 值后补的全角空格数,把下划线补到同一条长度
# (课程名称按任务书原文有 17 个字宽,比模板原来的线长;其余四条按它补齐,五条线等长)
HALF = {"课程名称": 0, "课题名称": 1, "指导教师": 1, "学期": 1, "所在系别": 1}        # 值后再补的半角空格数,微调用
STUDENTS = [("2025091601011", "丰鹏扬"), ("2025091601016", "郑晨曦"),
            ("2025091601005", "王际超"), ("2025091601003", "杨谨淳")]

d = docx.Document(TPL)
n = 0
for box in d.element.body.iter(qn("w:txbxContent")):      # 封面文本框有 Choice/Fallback 两份,逐份填写
    for p in box.iter(qn("w:p")):
        if p.getparent().tag == qn("w:tc"):
            continue                                        # 表格里的段落另行处理
        txt = "".join(t.text or "" for t in p.iter(qn("w:t")))
        key = re.sub(r"\s+", "", txt).split("：")[0]
        if key not in VALUES:
            continue
        runs = p.findall(qn("w:r"))
        under = [r for r in runs if r.find(qn("w:rPr")) is not None
                 and r.find(qn("w:rPr")).find(qn("w:u")) is not None]
        text_runs = [r for r in under if r.find(qn("w:t")) is not None]
        if not text_runs:
            continue
        # 模板用一串带下划线的制表符画线:去掉制表符 run,把值写进带下划线的文本 run
        t = text_runs[0].find(qn("w:t"))
        t.text = " %s %s%s" % (VALUES[key], "　" * PAD[key], " " * HALF[key])
        t.set(XS, "preserve")
        for r in under:
            if r.find(qn("w:t")) is None:
                r.getparent().remove(r)
        for r in text_runs[1:]:
            r.getparent().remove(r)
        n += 1
    for tbl in box.iter(qn("w:tbl")):
        rows = tbl.findall(qn("w:tr"))
        for (sid, name), tr in zip(STUDENTS, rows[1:1 + len(STUDENTS)]):
            tcs = tr.findall(qn("w:tc"))
            for tc, val in zip(tcs[1:3], (sid, name)):
                p = tc.find(qn("w:p"))
                for old in p.findall(qn("w:r")):
                    p.remove(old)
                r = OxmlElement("w:r")
                rpr = OxmlElement("w:rPr")
                for tag in ("w:rFonts", "w:color"):         # 字体照抄本行的序号单元格
                    src = next(iter(tcs[0].iter(qn(tag))), None)
                    if src is not None:
                        rpr.append(copy.deepcopy(src))
                rf = rpr.find(qn("w:rFonts"))
                if rf is not None:
                    rf.set(qn("w:eastAsia"), "宋体")
                if rpr.find(qn("w:color")) is None:
                    c = OxmlElement("w:color"); c.set(qn("w:val"), "000000"); rpr.append(c)
                r.append(rpr)
                t = OxmlElement("w:t"); t.text = val; r.append(t)
                p.append(r)
                n += 1
d.save(OUT)
sys.stdout.buffer.write(("填写 %d 处 -> %s\n" % (n, OUT)).encode("utf-8"))
