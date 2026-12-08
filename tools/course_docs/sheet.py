# -*- coding: utf-8 -*-
# 把一组同样大小的图片拼成一张总览图
# 用法: python -I sheet.py <图片目录> <输出png> <列数> <每格宽>
import sys, os, glob
from PIL import Image

D, OUT, COLS, TW = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
files = sorted(glob.glob(os.path.join(D, "*.png")))
ims = [Image.open(f).convert("RGB") for f in files]
th = round(TW * ims[0].height / ims[0].width)
rows = (len(ims) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * (TW + 6), rows * (th + 6)), (128, 128, 128))
for k, im in enumerate(ims):
    sheet.paste(im.resize((TW, th), Image.LANCZOS), ((k % COLS) * (TW + 6), (k // COLS) * (th + 6)))
sheet.save(OUT)
print("tiled", len(ims), "->", os.path.basename(OUT), sheet.size)
