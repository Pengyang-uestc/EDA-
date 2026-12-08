# -*- coding: utf-8 -*-
# 把两段录屏剪成演示视频:
#   片头 → 未仿真 → F5 开始仿真(输入 11) → 四次切换开关(10 / 00 / 01 / 11) → F7 波形(放大、放慢) → 片尾
# 用法: python -I make_demo.py <工作目录> <输出mp4> [源A 源B]
#
# 素材说明:
#   · 录屏里会录进桌面操作工具的浮层(画在鼠标指针旁的淡紫色气泡)。源A 里它固定落在电路左侧的
#     空白网格上(x 277~557, y 350~437),所以用参考帧同一位置的干净网格把这一块盖掉;
#     源B 录制时鼠标停在窗口底部状态栏,浮层在裁剪区之外,不需要处理。
#   · 每次点击后约 1.5 秒内开关旁的浮层在淡入淡出(逐帧差分,见 scan_src.py),
#     所以每个状态只取“变化 1.8 秒后 → 下一次变化前”的区间。
#   · 各步在录屏里的秒数(点前的数字是日志时刻,换算得到):
#     源A: F6 8.5  F5 14.6  点击 21.0 / 27.6 / 34.3 / 41.1      源B: F7 后窗口画完 46.1
import os, shutil, subprocess, sys

WORK = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2])
SRC_A = sys.argv[3] if len(sys.argv) > 3 else "segD.mp4"
SRC_B = sys.argv[4] if len(sys.argv) > 4 else "segF.mp4"
os.chdir(WORK)
# 从文件读滤镜图时,选项值会多经过一层解析,路径里的冒号很麻烦:把字体拷到工作目录用相对路径
if not os.path.exists("msyh.ttc"):
    shutil.copy("C:/Windows/Fonts/msyh.ttc", "msyh.ttc")
FONT = "msyh.ttc"
NAVY, TEAL = "0x0E2A47", "0x5EEAD4"
FPS = 30

def write(name, text):
    with open(name + ".txt", "w", encoding="utf-8") as f:
        f.write(text)
    return name + ".txt"

def sub(name, text, t0, t1, y, size=30, color="white"):
    """底部字幕:深色半透明底框,居中。"""
    return ("drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=%s:x=(w-text_w)/2:y=%s:"
            "enable='between(t,%.2f,%.2f)':box=1:boxcolor=%s@0.82:boxborderw=14," % (
                FONT, write(name, text), size, color, y, t0, t1, NAVY))

def plain(name, text, size, color, y):
    return "drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=%s:x=(w-text_w)/2:y=%s," % (
        FONT, write(name, text), size, color, y)

# ---------- 段A:主窗口,六个状态各取一段干净区间 ----------
F6, F5, C = 8.5, 14.6, (21.0, 27.6, 34.3, 41.1)
A_SEGS = [(F6 + 0.8, F6 + 4.8)] + [(F5 + 0.8, F5 + 4.8)] + [(t + 1.8, t + 4.9) for t in C]
INTRO_D = 2.4
T0 = INTRO_D
bounds = []
for a, b in A_SEGS:
    bounds.append((T0, T0 + (b - a))); T0 += (b - a)
A_DUR = T0 - INTRO_D
A = [("a1", "① 半加器电路：开关 U1、U2 是输入；异或门 U3 输出“和”，与门 U4 输出“进位”"),
     ("a2", "② 按 F5 开始组合逻辑仿真（输入 11）：导线按电位着色，红色 = 高电平；和 = 0，进位 = 1"),
     ("a3", "③ 点击开关 U2 → 输入 10：和 = 1，进位 = 0"),
     ("a4", "输入 00：和 = 0，进位 = 0"),
     ("a5", "输入 01：和 = 1，进位 = 0"),
     ("a6", "输入 11：和 = 0，进位 = 1")]

# ---------- 段B:波形窗口(屏幕 [164,182] 起 1448×829,即抓屏坐标 [114,144]),放大并放慢 ----------
B0, B1, BS = 46.6, 50.4, 0.8
B_DUR = (B1 - B0) / BS
B1_SUB = ("b1", "④ 按 F7 打开时序波形窗口：每一格 = 一次仿真步进，高电平 = 1，低电平 = 0", 0.2, B_DUR)
B2_SUB = ("b2", "刚才四次切换开关的位置出现跳变沿：U3（异或）= 和，U4（与）= 进位", 1.4, B_DUR)
OUTRO_D = 3.4

# 参考帧(源A 第 3 秒,浮层不在这一块)上盖掉浮层用的小图
PATCH = "_patch.png"
PX, PY, PW, PH = 268, 342, 300, 106
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "3.0", "-i", SRC_A,
                "-frames:v", "1", "-vf", "crop=%d:%d:%d:%d" % (PW, PH, PX, PY), PATCH], check=True)

head = [("h1", "MyEDA 功能演示", 56, "white", "h*0.36"),
        ("h2", "半加器电路：组合逻辑仿真与时序波形", 30, "white", "h*0.50"),
        ("h3", "进阶式挑战性综合项目 I · 数字电路原理图编辑与组合逻辑仿真软件", 21, "0x9DC3E6", "h*0.585")]
tail = [("t1", "半加器真值表", 36, "white", "h*0.30"),
        ("t2", "00 → 和 0，进位 0            01 → 和 1，进位 0", 30, "white", "h*0.44"),
        ("t3", "10 → 和 1，进位 0            11 → 和 0，进位 1", 30, "white", "h*0.52"),
        ("t4", "仿真结果与理论一致", 30, TEAL, "h*0.64")]

n = len(A_SEGS)
g = ["[0:v]split=%d%s;" % (n, "".join("[z%d]" % i for i in range(n)))]
for i, (a, b) in enumerate(A_SEGS):
    g.append("[z%d]trim=start=%.2f:end=%.2f,setpts=PTS-STARTPTS,fps=%d[p%d];" % (i, a, b, FPS, i))
g.append("".join("[p%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0,crop=1778:1000:0:0[ac];" % n)
g.append("[ac][2:v]overlay=%d:%d:shortest=1,scale=1600:900,setsar=1,fps=%d," % (PX, PY, FPS)
         + "".join(sub(nm, t, bounds[i][0], bounds[i][1], "h-78") for i, (nm, t) in enumerate(A)).rstrip(",") + "[a];")
partB = ("[1:v]trim=start=%.2f:end=%.2f,setpts=(PTS-STARTPTS)/%.1f,"
         "crop=1448:480:114:144,scale=1600:531,setsar=1,pad=1600:900:0:60:color=%s,fps=%d," % (B0, B1, BS, NAVY, FPS)
         + sub(*B1_SUB, y="640") + sub(*B2_SUB, y="730", size=27, color=TEAL))
g.append(partB.rstrip(",") + "[b];")
g.append("color=c=%s:s=1600x900:r=%d:d=%.1f," % (NAVY, FPS, INTRO_D)
         + "".join(plain(*h) for h in head).rstrip(",") + "[i];")
g.append("color=c=%s:s=1600x900:r=%d:d=%.1f," % (NAVY, FPS, OUTRO_D)
         + "".join(plain(*t) for t in tail).rstrip(",") + "[o];")
g.append("[i][a][b][o]concat=n=4:v=1:a=0[v]")
with open("_graph.txt", "w", encoding="utf-8") as f:
    f.write("".join(g))

cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
       "-i", SRC_A, "-i", SRC_B,
       "-loop", "1", "-framerate", str(FPS), "-i", PATCH,     # 盖浮层用的小图,循环铺满整段
       "-/filter_complex", "_graph.txt", "-map", "[v]",       # ffmpeg 7+: -/<选项> <文件> 从文件读选项值
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
       "-movflags", "+faststart", OUT]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
if r.returncode != 0:
    print("ffmpeg exit", r.returncode, r.stderr.strip()[-500:])
    sys.exit(1)
total = INTRO_D + A_DUR + B_DUR + OUTRO_D
print("输出: %.1f 秒, %.0f KB" % (total, os.path.getsize(OUT) / 1024))
print("段A 各状态区间(片内秒):", " ".join("%.1f-%.1f" % b for b in bounds))
print("波形段 %.1f-%.1f s" % (INTRO_D + A_DUR, INTRO_D + A_DUR + B_DUR))
