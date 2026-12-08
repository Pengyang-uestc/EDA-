# -*- coding: utf-8 -*-
# 扫描录屏:列出画面发生变化的时刻(相邻帧差分),并按指定时刻导出拼图供目检
# 用法: python -I scan_src.py <mp4> <输出png 或 -> [t1 t2 ...]
import sys, os, subprocess
import numpy as np
from PIL import Image

MP4, OUT = os.path.abspath(sys.argv[1]), sys.argv[2]
times = [float(t) for t in sys.argv[3:]]
FPS = 10

def frames(path, w, h):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
                        "-vf", "fps=%d,scale=%d:%d" % (FPS, w, h), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    buf = np.frombuffer(p.stdout, np.uint8)
    n = len(buf) // (w * h * 3)
    return buf[:n * w * h * 3].reshape(n, h, w, 3)

W, H = 592, 396                     # 缩到 1/3 做差分
fr = frames(MP4, W, H).astype(np.int16)
n = len(fr)
changed = (np.abs(fr[1:] - fr[:-1]).max(axis=3) > 40).reshape(n - 1, -1).sum(1) * 9
print("总帧数 %d(%.1f 秒)" % (n, n / FPS))
print("变化时刻(秒: 变化像素数, 原图像素):",
      " ".join("%.1f:%d" % ((i + 1) / FPS, c) for i, c in enumerate(changed) if c > 40) or "无")

if OUT != "-" and times:
    tw, th, cols = 592, 396, 4
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), "black")
    for k, t in enumerate(times):
        im = Image.fromarray(fr[min(int(t * FPS), n - 1)].astype(np.uint8))
        sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
    sheet.save(OUT)
    print("拼图已存:", " ".join("%.1f" % t for t in times), "->", os.path.basename(OUT))
