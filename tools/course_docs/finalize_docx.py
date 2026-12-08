# -*- coding: utf-8 -*-
# 用本机 Word(COM) 处理 docx 的独立小步骤,每步单独起停 Word,便于限时与排障
#   python -I finalize_docx.py <docx> toc            更新目录页码并保存
#   python -I finalize_docx.py <docx> pdf <out.pdf>  只读打开并导出 PDF
#   python -I finalize_docx.py <pdf>  stats          用 PDF 解析库逐页统计(字符/图),标出稀疏页
# 注:导入 pythoncom 后 stdout 编码会被改掉,输出一律按 UTF-8 字节直接写出
import sys, os

def emit(s):
    sys.stdout.buffer.write((s + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()

mode = sys.argv[2]
if mode == "stats":
    import fitz
    doc = fitz.open(sys.argv[1])
    emit("PDF 页数: %d" % doc.page_count)
    sparse = []
    for i, page in enumerate(doc):
        txt = page.get_text().strip()
        n = len(txt)
        ni = len(page.get_images(full=True))
        # 矢量图(如 matplotlib 导出的 PNG 是位图;wmf/矢量则 drawings 多)
        nd = len(page.get_drawings())
        if n < 150 and ni == 0 and nd < 40:
            sparse.append(i + 1)
        emit("   p%02d 字符=%4d 图=%d 矢量元素=%4d | %s" % (i + 1, n, ni, nd, txt[:40].replace("\n", " ")))
    emit("可疑稀疏页(字符<150且无图): %s" % sparse)
    sys.exit(0)

import win32com.client, pythoncom
DOC = os.path.abspath(sys.argv[1])
pythoncom.CoInitialize()
word = win32com.client.DispatchEx("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
doc = None
try:
    emit("[%s] 打开…" % mode)
    doc = word.Documents.Open(DOC, ReadOnly=(mode == "pdf"), AddToRecentFiles=False)
    if mode == "toc":
        doc.Fields.Update()
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        emit("[%s] 目录已更新: %d 条" % (mode, doc.TablesOfContents(1).Range.Paragraphs.Count))
        doc.Save()
        emit("[%s] 已保存  页数=%d 分节=%d 表格=%d 内嵌图=%d" % (
            mode, doc.ComputeStatistics(2), doc.Sections.Count, doc.Tables.Count, doc.InlineShapes.Count))
        for line in doc.TablesOfContents(1).Range.Text.replace("\r", "\n").split("\n"):
            if line.strip():
                emit("    " + line.strip()[:50])
    elif mode == "pdf":
        doc.ExportAsFixedFormat(os.path.abspath(sys.argv[3]), 17)
        emit("[pdf] 已导出 %d bytes" % os.path.getsize(sys.argv[3]))
finally:
    try:
        if doc is not None:
            doc.Close(False)
    except Exception:
        pass
    word.Quit()
emit("[%s] 完成" % mode)
