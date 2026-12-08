# -*- coding: utf-8 -*-
# 用 PowerPoint(COM,不开窗口、只读)把 pptx 每页导出成 PNG,用来核对真实渲染效果
# 用法: python -I render_ppt.py <pptx> <输出目录> [宽度]
import sys, os
import pythoncom, win32com.client

PPTX, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 1600
os.makedirs(OUT, exist_ok=True)
pythoncom.CoInitialize()
app = win32com.client.Dispatch("PowerPoint.Application")
mine = app.Presentations.Count == 0            # 用户的 PowerPoint 本来没开着文档时,做完才退出
pres = app.Presentations.Open(PPTX, True, False, False)   # 只读、不另存、不开窗口
try:
    n = pres.Slides.Count
    h = round(WIDTH * pres.PageSetup.SlideHeight / pres.PageSetup.SlideWidth)
    for i in range(1, n + 1):
        pres.Slides(i).Export(os.path.join(OUT, "s%02d.png" % i), "PNG", WIDTH, h)
finally:
    pres.Close()
    if mine:
        app.Quit()
sys.stdout.buffer.write(("已导出 %d 页 -> %s\n" % (n, OUT)).encode("utf-8"))
