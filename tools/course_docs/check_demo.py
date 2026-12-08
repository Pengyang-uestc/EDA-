# -*- coding: utf-8 -*-
# 检查演示视频:逐帧统计紫色系统触控标记的残留,并导出关键时刻的拼图供目检
# 用法: python -I check_demo.py <mp4> <输出png> [源mp4@秒 ...]   例: segA2.mp4@19.17
import sys, os, subprocess
import numpy as np
from PIL import Image
import matplotlib.colors as mc

MP4, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
W, H, FPS = 1600, 900, 10

def frames(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
                        "-vf", "fps=%d" % FPS, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    buf = np.frombuffer(p.stdout, np.uint8)
    n = len(buf) // (W * H * 3)
    return buf[:n * W * H * 3].reshape(n, H, W, 3)

def purple_count(fr):
    """色相落在紫—品红区间、且有一定饱和度和亮度的像素数(隔行隔列采样后 ×4)。"""
    hsv = mc.rgb_to_hsv(fr[:, ::2, ::2, :].astype(np.float32) / 255.0)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = (h > 250 / 360.0) & (h < 330 / 360.0) & (s > 0.25) & (v > 0.25)
    return m.reshape(m.shape[0], -1).sum(1) * 4

fr = frames(MP4)
cnt = purple_count(fr)
print("总帧数 %d(%.1f 秒);每帧紫色像素 最多 %d,中位 %d" % (len(cnt), len(cnt) / FPS, cnt.max(), np.median(cnt)))
bad = [(i / FPS, c) for i, c in enumerate(cnt) if c > 150]
print("紫色像素 >150 的时刻:", " ".join("%.1fs(%d)" % b for b in bad) or "无")

times = [1.2, 4.0, 8.0, 11.8, 15.0, 18.0, 21.0, 23.5, 26.5, 29.5]
tw, th, cols = 800, 450, 3
rows = (len(times) + cols - 1) // cols
sheet = Image.new("RGB", (tw * cols, th * rows), "black")
for k, t in enumerate(times):
    im = Image.fromarray(fr[min(int(t * FPS), len(fr) - 1)]).resize((tw, th), Image.LANCZOS)
    sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
sheet.save(OUT)
print("拼图已存:", " ".join("%.1f" % t for t in times), "->", os.path.basename(OUT))

# 可选:对源录屏的指定时刻做同样的统计,用来确认“紫色”判据确实能抓到触控标记
for spec in sys.argv[3:]:
    src, t = spec.rsplit("@", 1)
    f = frames(src)[int(float(t) * FPS):int(float(t) * FPS) + 1]
    print("源 %s @%ss:紫色像素 %d" % (os.path.basename(src), t, purple_count(f)[0]))
