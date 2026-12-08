# -*- coding: utf-8 -*-
# 用 matplotlib 绘制 MyEDA 总结报告所需的 5 张软件工程建模图
# 用法: python -I diagrams.py   输出到仓库 docs/images/diagrams/
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, FancyArrowPatch, Circle
from matplotlib import font_manager

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "images", "diagrams")
os.makedirs(OUT, exist_ok=True)

avail = {f.name for f in font_manager.fontManager.ttflist}
for c in ("Microsoft YaHei", "SimHei", "SimSun"):
    if c in avail:
        plt.rcParams["font.sans-serif"] = [c]
        break
plt.rcParams["axes.unicode_minus"] = False

EC = "#1f4e79"   # 边框深蓝
FC = "#dce6f1"   # 填充浅蓝
AC = "#c00000"   # 箭头红

def newfig(w=8, h=6):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax

def box(ax, x, y, w, h, text, fs=10, fc=FC, ec=EC, round_=True, bold=False):
    style = "round,pad=0.02,rounding_size=2" if round_ else "square,pad=0.02"
    p = FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fc, ec=ec, lw=1.4)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color="#1a1a1a", wrap=True,
            fontweight="bold" if bold else "normal")
    return (x, y, w, h)

def ell(ax, x, y, w, h, text, fs=10):
    e = Ellipse((x, y), w, h, fc=FC, ec=EC, lw=1.4)
    ax.add_patch(e)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color="#1a1a1a")
    return (x - w / 2, y - h / 2, w, h)

def actor(ax, x, y, text, fs=10):
    ax.add_patch(Circle((x, y + 8), 2.4, fc="white", ec=EC, lw=1.4))
    ax.plot([x, x], [y + 5.6, y - 2], color=EC, lw=1.4)
    ax.plot([x - 3, x + 3], [y + 4, y + 4], color=EC, lw=1.4)
    ax.plot([x, x - 2.5], [y - 2, y - 8], color=EC, lw=1.4)
    ax.plot([x, x + 2.5], [y - 2, y - 8], color=EC, lw=1.4)
    ax.text(x, y - 11, text, ha="center", va="top", fontsize=fs, fontweight="bold")

def arrow(ax, p1, p2, label="", fs=8, dashed=False, color=AC):
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14,
                        color=color, lw=1.3,
                        linestyle="--" if dashed else "-")
    ax.add_patch(a)
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx, my + 1.5, label, ha="center", va="bottom", fontsize=fs, color="#333333")

def line(ax, p1, p2, color=EC):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=1.2)

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)

# ---------- 1 用例图 ----------
def use_case():
    fig, ax = newfig(8, 6)
    actor(ax, 12, 55, "学生用户")
    ax.add_patch(Rectangle((32, 8), 62, 84, fc="none", ec=EC, lw=1.2, linestyle="--"))
    ax.text(63, 95, "MyEDA 数字电路原理图编辑与仿真系统", ha="center", fontsize=10, fontweight="bold")
    cases = ["搭建原理图电路\n(放置门/开关/灯/触发器)",
             "编辑元件与连线\n(选择/移动/复制/撤销)",
             "运行组合逻辑仿真\n(实时传播/电位着色)",
             "保存与打开工程\n(结构化 JSON 存档)",
             "导出标准交换文件\n(KiCad / gEDA)"]
    ys = [82, 65, 48, 31, 14]
    for t, y in zip(cases, ys):
        ell(ax, 66, y, 50, 12, t, fs=9)
        line(ax, (17, 55), (41, y))
    save(fig, "use_case.png")

# ---------- 2 状态图 ----------
def state_diagram():
    fig, ax = newfig(8, 5)
    box(ax, 5, 55, 20, 12, "已打开\n(干净)", fs=10)
    box(ax, 40, 55, 22, 12, "编辑中\n(未保存)", fs=10)
    box(ax, 74, 55, 22, 12, "仿真运行中\n(只读)", fs=10)
    box(ax, 40, 15, 22, 12, "已保存\n(干净)", fs=10)
    ax.add_patch(Circle((10, 85), 1.6, fc="#1a1a1a", ec="#1a1a1a"))
    arrow(ax, (10, 83.4), (12, 67), "打开工程")
    arrow(ax, (25, 63), (40, 63), "编辑操作")
    arrow(ax, (62, 63), (74, 63), "F5 运行仿真")
    arrow(ax, (74, 55), (62, 27), "F6 停止")
    arrow(ax, (40, 27), (25, 55), "保存(Ctrl+S)")
    arrow(ax, (51, 55), (51, 27), "另存/自动", fs=8)
    ax.text(88, 40, "仿真期间\n编辑受限", ha="center", fontsize=8, color="#555555")
    save(fig, "state_diagram.png")

# ---------- 3 数据流图 ----------
def data_flow():
    fig, ax = newfig(9, 5)
    box(ax, 2, 60, 18, 14, "元件库定义\n(门/开关/灯/自定义)", fs=9)
    box(ax, 28, 60, 18, 14, "画布编辑\n(放置/连线)", fs=9)
    box(ax, 54, 60, 18, 14, "画布元件\n与连线模型", fs=9)
    box(ax, 80, 60, 18, 14, "电气网表\n(网络/引脚)", fs=9)
    box(ax, 54, 22, 18, 14, "组合逻辑\n仿真引擎", fs=9)
    box(ax, 80, 22, 18, 14, "仿真结果\n(电位/着色)", fs=9)
    box(ax, 28, 22, 18, 14, "KiCad / gEDA\n交换文件", fs=9)
    arrow(ax, (20, 67), (28, 67), "元件定义")
    arrow(ax, (46, 67), (54, 67), "图形结构")
    arrow(ax, (72, 67), (80, 67), "连接提取")
    arrow(ax, (89, 60), (72, 36), "网表驱动")
    arrow(ax, (63, 36), (63, 60), "结果回写")
    arrow(ax, (54, 29), (46, 29), "网表导出")
    actor(ax, 14, 30, "学生用户")
    arrow(ax, (18, 38), (30, 60), "交互操作")
    save(fig, "data_flow.png")

# ---------- 4 类图 ----------
def class_diagram():
    fig, ax = newfig(9, 6.5)
    def cls(x, y, w, name, attrs, ops):
        n = len(attrs) + len(ops)
        h = 14 + 3.4 * n            # 标题区 + 行高×行数 + 分隔间隙 + 底边距(留足,避免末行压线)
        ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=EC, lw=1.4))
        ax.text(x + w / 2, y - 4, name, ha="center", va="center", fontsize=10, fontweight="bold")
        ax.plot([x, x + w], [y - 7, y - 7], color=EC, lw=1)
        yy = y - 10.2
        for a in attrs:
            ax.text(x + 1.2, yy, a, fontsize=8, va="top"); yy -= 3.4
        sep2 = yy + 1.0             # 属性区与操作区的分隔线
        ax.plot([x, x + w], [sep2, sep2], color=EC, lw=1)
        yy -= 1.6
        for o in ops:
            ax.text(x + 1.2, yy, o, fontsize=8, va="top"); yy -= 3.4
        return (x, y - h, w, h)  # 返回底部 y
    b1 = cls(4, 96, 26, "CircuitModel", ["- components: List", "- wires: List", "- defs: LibDefs"],
        ["+ addComponent()", "+ connect()", "+ buildNetlist()"])
    cls(38, 96, 24, "Component", ["- id, type", "- pos, refdes", "- pins: List"],
        ["+ move()", "+ getPinPos()"])
    cls(70, 96, 24, "Wire", ["- points: List", "- net: int"],
        ["+ addPoint()", "+ split()"])
    b2 = cls(4, 50, 26, "Document", ["- dirty: bool", "- readOnly: bool", "- undoStack"],
        ["+ newFile()", "+ save()", "+ undo()/redo()"])
    b3 = cls(38, 50, 26, "Simulation", ["- model: CircuitModel", "- levels: Map"],
        ["+ simulateCircuit()", "+ simulationTick()"])
    b4 = cls(70, 50, 26, "Exporter", ["- format: str"],
        ["+ exportKiCadNetlist()", "+ exportGedaNetlist()", "+ exportGedaPcb()"])
    # 横向关联
    arrow(ax, (30, 82), (38, 82), "1..*")
    arrow(ax, (62, 82), (70, 82), "1..*")
    # 纵向:Simulation 持有 CircuitModel;Document 持有模型;Exporter 导出模型
    arrow(ax, (17, b1[1]), (17, 50), "")      # CircuitModel -> Document(持有)
    arrow(ax, (51, b1[1]), (51, 50), "持有")   # CircuitModel -> Simulation
    arrow(ax, (83, b1[1]), (83, 50), "")      # CircuitModel -> Exporter
    ax.text(2, 99, "注:展示核心类与关联,已省略辅助类", fontsize=8, color="#555555")
    save(fig, "class_diagram.png")

# ---------- 5 模块图 ----------
def module_diagram():
    fig, ax = newfig(8, 6)
    box(ax, 30, 86, 40, 10, "MyEDA 应用主程序", fs=11, bold=True)
    box(ax, 3, 60, 21, 16, "界面层 (A)\n主窗口/菜单\n工具栏/属性表\n元件库对话框", fs=8)
    box(ax, 28, 60, 21, 16, "画布层 (B)\n渲染/网格吸附\n选择编辑/撤销\n缩放平移", fs=8)
    box(ax, 53, 60, 21, 16, "文件层 (C)\nJSON 存档校验\n网表/KiCad\ngEDA 导出", fs=8)
    box(ax, 78, 60, 19, 16, "仿真层 (D)\n组合逻辑传播\n测试/构建\n演示验证", fs=8)
    box(ax, 20, 34, 60, 14, "公共电路数据模型 + 文档状态机\n(元件/连线/元件库/网络;脏标记/只读/撤销栈)", fs=9)
    box(ax, 12, 12, 76, 12, "C++17  ·  wxWidgets (GUI)  ·  CMake (构建)  ·  自动化测试", fs=9)
    for x in (13.5, 38.5, 63.5, 87.5):
        arrow(ax, (50, 86), (x, 76), "")
        arrow(ax, (x, 60), (x if 20 < x < 80 else 50, 48), "")
    arrow(ax, (50, 34), (50, 24), "")
    save(fig, "module_diagram.png")

use_case(); state_diagram(); data_flow(); class_diagram(); module_diagram()
print("ALL DONE")
