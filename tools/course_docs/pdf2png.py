# -*- coding: utf-8 -*-
# 把 PDF 各页渲染成一张横向拼接的 PNG,用来目检版面
# 用法: python -I pdf2png.py <pdf> <输出png> [dpi]
import sys
import fitz
from PIL import Image

doc = fitz.open(sys.argv[1])
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 100
ims = []
for page in doc:
    pix = page.get_pixmap(dpi=dpi, alpha=False)
    ims.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
gap = 12
sheet = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) + 1), max(i.height for i in ims) + 2 * gap), (128, 128, 128))
x = gap
for im in ims:
    sheet.paste(im, (x, gap)); x += im.width + gap
sheet.save(sys.argv[2])
print("pages", len(ims), "size", sheet.size)
