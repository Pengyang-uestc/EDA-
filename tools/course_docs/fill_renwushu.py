# -*- coding: utf-8 -*-
# 预填老师给的《课题任务书》里学生能确定的栏位:指导教师姓名。
#   教师电话、教师邮箱本机资料里没有,留空(拿到后填进 PHONE / EMAIL 再跑一次);
#   签名和日期由指导老师手写,不动。老师给的原件原样保留在 docs/课程资料/,这里产出一份“(预填)”。
# 用法: python -I fill_renwushu.py <老师给的任务书docx> <输出docx>
import sys, copy
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TPL, OUT = sys.argv[1], sys.argv[2]
TEACHER = "何中海"
PHONE = ""      # 有号码再填
EMAIL = ""      # 有邮箱再填

def tc_text(tc):
    return "".join(t.text or "" for t in tc.iter(qn("w:t"))).strip()

def set_tc(tc, value):
    """照老师已填栏位的式样写入:华文仿宋 11 磅、不加粗、左对齐(字体设置取自空格子自己的段落标记)。"""
    p = tc.find(qn("w:p"))
    pPr = p.find(qn("w:pPr"))
    rpr_src = pPr.find(qn("w:rPr")) if pPr is not None else None
    r = OxmlElement("w:r")
    if rpr_src is not None:
        r.append(copy.deepcopy(rpr_src))
    t = OxmlElement("w:t"); t.text = value; r.append(t)
    p.append(r)

d = docx.Document(TPL)
done = []
for tbl in d.tables:
    for tr in tbl._tbl.findall(qn("w:tr")):
        cs = tr.findall(qn("w:tc"))
        for i, tc in enumerate(cs):
            label = tc_text(tc)
            for key, val in (("指导教师", TEACHER), ("教师电话", PHONE), ("教师邮箱", EMAIL)):
                if label == key and val and i + 1 < len(cs) and not tc_text(cs[i + 1]):
                    set_tc(cs[i + 1], val); done.append(key)
d.save(OUT)
sys.stdout.buffer.write(("填写 %s -> %s\n" % (done, OUT)).encode("utf-8"))
