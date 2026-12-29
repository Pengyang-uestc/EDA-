// MyEDA 结题答辩 PPT 生成(pptxgenjs)—— 8 分钟正式版,14 页
// 页序按"四人连续上场"排列:丰鹏扬(1-3) → 郑晨曦(4-6) → 王际超(7-10) → 杨谨淳(11-12) → 丰鹏扬(13-14)
// 用法: 在 tools/ 目录下先 npm install,再 node build_ppt8.js
//   输出 ../docs/课程资料/MyEDA结题答辩.pptx(14 页,第 3 页内嵌演示视频);配图在 tools/ppt_assets/
const pptxgen = require("pptxgenjs");
const path = require("path");
const A = p => path.join(__dirname, "ppt_assets", p);
const VIDEO = process.env.MYEDA_VIDEO || path.join(__dirname, "..", "docs", "课程资料", "MyEDA演示视频.mp4");
const OUT = process.env.MYEDA_PPTX || path.join(__dirname, "..", "docs", "课程资料", "MyEDA结题答辩.pptx");

const W = 13.33, H = 7.5, M = 0.5;
// 配色:BACKGROUND 深海军蓝(PCB 阻焊) / PRIMARY 结构蓝 / ACCENT 示波器青
const C = { bg: "0E2A47", pri: "17457E", acc: "0D9488", txt: "1E293B", mut: "64748B",
            lite: "EAF1F8", line: "D8E2EE", white: "FFFFFF" };
const F = "微软雅黑";
const TOTAL = 14;

let p = new pptxgen();
p.layout = "LAYOUT_WIDE";
p.author = "MyEDA 项目组";
p.title = "MyEDA 结题答辩";

const bu = () => ({ code: "2022", indent: 12 });
const sh = () => ({ type: "outer", color: "1E293B", blur: 8, offset: 2, angle: 90, opacity: 0.16 });

function pageNum(s, i) {
  s.addText(`${String(i).padStart(2, "0")} / ${TOTAL}`,
    { x: W - 1.4, y: H - 0.42, w: 1.1, h: 0.3, fontSize: 11, fontFace: F, color: C.mut, align: "right", margin: 0 });
}
function title(s, t, sub) {
  s.addText(t, { x: M, y: 0.35, w: W - 2 * M, h: 0.62, fontSize: 29, bold: true, fontFace: F, color: C.pri, margin: 0 });
  if (sub) s.addText(sub, { x: M, y: 0.98, w: W - 2 * M, h: 0.34, fontSize: 13.5, fontFace: F, color: C.mut, margin: 0 });
}
function imgBox(s, img, x, y, w, h) {
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: x - 0.05, y: y - 0.05, w: w + 0.1, h: h + 0.1,
    rectRadius: 0.07, fill: { color: C.white }, line: { color: C.line, width: 1 }, shadow: sh() });
  s.addImage({ path: img, x, y, w, h, sizing: { type: "contain", w, h } });
}
function card(s, x, y, w, h, fill) {
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.09,
    fill: { color: fill || C.lite }, line: { color: C.line, width: 0.75 } });
}

/* ---------- 1 封面(丰鹏扬 15 秒) ---------- */
let s = p.addSlide(); s.background = { color: C.bg };
s.addText("MyEDA", { x: 1.1, y: 1.5, w: 11, h: 1.3, fontSize: 64, bold: true, fontFace: F, color: C.white, margin: 0 });
s.addText("数字电路原理图编辑与组合逻辑仿真软件", { x: 1.15, y: 2.9, w: 11, h: 0.55, fontSize: 22, fontFace: F, color: "9DC3E6", margin: 0 });
s.addText("进阶式挑战性综合项目 I · 结题答辩 · 课题：电路原理图编辑器设计与实现", { x: 1.15, y: 3.55, w: 11.6, h: 0.4, fontSize: 14.5, fontFace: F, color: C.acc, margin: 0 });
s.addText([
  { text: "小组成员", options: { color: "9DC3E6", breakLine: true } },
  { text: "丰鹏扬(组长) · 郑晨曦 · 王际超 · 杨谨淳", options: { color: C.white, bold: true } },
], { x: 1.15, y: 4.6, w: 8, h: 0.85, fontSize: 16, fontFace: F, margin: 0, paraSpaceAfter: 6 });
s.addText([
  { text: "指导教师", options: { color: "9DC3E6", breakLine: true } },
  { text: "何中海", options: { color: C.white, bold: true } },
], { x: 1.15, y: 5.5, w: 8, h: 0.85, fontSize: 16, fontFace: F, margin: 0, paraSpaceAfter: 6 });
s.addText("2027 年 1 月", { x: 1.15, y: 6.55, w: 8, h: 0.4, fontSize: 13, fontFace: F, color: "7E9CBC", margin: 0 });

/* ---------- 2 项目概览(丰鹏扬 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "项目概览:一条完整的数字电路设计链路",
  "C++17 + wxWidgets + CMake · 画电路 → 仿真 → 存档 → 导出 KiCad / gEDA → 真实 PCB 工具布线");
const stats = [
  ["227", "项自动化测试全通过", "test_sim 89 + modules 53 + canvas 85"],
  ["4", "大功能模块", "界面 / 画布 / 文件 / 仿真"],
  ["2", "条工业 EDA 互操作链路", "KiCad 与 gEDA 双格式导出"],
  ["20/20", "pcb-rnd 飞线自动布通", "全加器 · 0 短路 · 13 个 Gerber"],
];
stats.forEach((st, i) => {
  const x = M + i * 3.13;
  card(s, x, 1.7, 2.93, 2.5, i === 3 ? "E6F4F1" : C.lite);
  s.addText(st[0], { x: x + 0.15, y: 1.95, w: 2.63, h: 1.1, fontSize: 54, bold: true, fontFace: F,
    color: i === 3 ? C.acc : C.pri, align: "center", margin: 0 });
  s.addText(st[1], { x: x + 0.15, y: 3.1, w: 2.63, h: 0.5, fontSize: 14, bold: true, fontFace: F, color: C.txt, align: "center", margin: 0 });
  s.addText(st[2], { x: x + 0.15, y: 3.62, w: 2.63, h: 0.5, fontSize: 10.5, fontFace: F, color: C.mut, align: "center", margin: 0 });
});
s.addText([
  { text: "面向数字电路课程实验场景:画得出、连得对、仿得准、交得出。", options: { breakLine: true } },
  { text: "任务 1–6 全部完成,任务 5(gEDA 定标)已按老师 PDF 全链路实机验证。" },
], { x: M, y: 4.7, w: W - 2 * M, h: 1.2, fontSize: 15, fontFace: F, color: C.txt, margin: 0, paraSpaceAfter: 8 });
pageNum(s, 2);

/* ---------- 3 成果演示(丰鹏扬 60 秒:播放视频) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "成果演示:原理图编辑、组合逻辑仿真与时序波形", "点击左侧画面播放演示视频(无声,带字幕)");
card(s, M - 0.05, 1.45, 7.75, 4.65, "F5F8FB");
// 封面用视频片头画面(pptxgenjs 要求 cover 是 base64 数据地址)
const COVER = "data:image/png;base64," + require("fs").readFileSync(A("img_intro.png")).toString("base64");
s.addMedia({ type: "video", path: VIDEO, cover: COVER, x: M, y: 1.5, w: 7.65, h: 4.3 });
s.addText("▶ 点击播放 · 半加器电路:开关切换 → 导线按电位着色 → F7 波形窗口", { x: M, y: 5.9, w: 7.65, h: 0.35, fontSize: 12, fontFace: F, color: C.mut, align: "center", margin: 0 });
imgBox(s, A("img_wave.png"), 8.6, 1.5, 4.23, 1.405);
s.addText("时序波形窗口(F7)——演示视频里的画面", { x: 8.6, y: 3.0, w: 4.23, h: 0.3, fontSize: 11.5, fontFace: F, color: C.mut, align: "center", margin: 0 });
s.addText([
  { text: "F5 仿真:点开关实时重算,导线按电位着色", options: { bullet: bu(), breakLine: true } },
  { text: "F7 波形:与仿真联动刷新,跳变沿对齐", options: { bullet: bu(), breakLine: true } },
  { text: "半加器真值表 00 / 01 / 10 / 11 全覆盖", options: { bullet: bu() } },
], { x: 8.6, y: 3.55, w: 4.3, h: 2.5, fontSize: 13, fontFace: F, color: C.txt, margin: 0, paraSpaceAfter: 10 });
pageNum(s, 3);

/* ---------- 4 系统架构(郑晨曦 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "系统架构:公共数据模型 + 四模块分层",
  "核心原则:数据是核心,界面只是把数据画出来 —— 渲染 / 仿真 / 导出共用同一权威模型");
imgBox(s, A("module_diagram.png"), 3.4, 1.5, 6.5, 5.4);
s.addText([
  { text: "界面层(A) 主窗口/菜单/属性表", options: { bullet: bu(), breakLine: true } },
  { text: "画布层(B) 渲染/选择/撤销重做", options: { bullet: bu(), breakLine: true } },
  { text: "文件层(C) 存档校验/网表导出", options: { bullet: bu(), breakLine: true } },
  { text: "仿真层(D) 按需求值/测试集成", options: { bullet: bu() } },
], { x: 10.1, y: 2.0, w: 2.9, h: 3.2, fontSize: 13, fontFace: F, color: C.txt, margin: 0, paraSpaceAfter: 10 });
pageNum(s, 4);

/* ---------- 5 三个复杂工程问题(郑晨曦 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "归纳的三个复杂工程问题", "来自需求分析,贯穿设计、实现与验证全程");
const probs = [
  ["01", "图形 ↔ 电气一致性", "原理图是图形(符号/拐点),仿真与导出依赖电气(网络/引脚)。拖动、增删连线同时影响两个视图,必须以单一权威数据模型驱动渲染、仿真与导出。"],
  ["02", "编辑状态跨模块一致", "撤销栈、未保存标记、只读约束、元件库变更横跨四个模块,任何一处不同步都会导致“撤销后不一致”“仿真中可编辑”等缺陷。"],
  ["03", "工业格式互操作", "KiCad 与 gEDA 格式迥异且无完整官方文档,需逆向对齐文本格式、坐标量级与封装模板,并保证导出文件被真实工具接受、进入布线流程。"],
];
probs.forEach((pr, i) => {
  const x = M + i * 4.28;
  card(s, x, 1.6, 4.05, 4.9, C.lite);
  s.addText(pr[0], { x: x + 0.25, y: 1.85, w: 1.4, h: 0.9, fontSize: 44, bold: true, fontFace: F, color: C.acc, margin: 0 });
  s.addText(pr[1], { x: x + 0.25, y: 2.85, w: 3.55, h: 0.5, fontSize: 17, bold: true, fontFace: F, color: C.pri, margin: 0 });
  s.addText(pr[2], { x: x + 0.25, y: 3.45, w: 3.55, h: 2.9, fontSize: 12.5, fontFace: F, color: C.txt, margin: 0, lineSpacingMultiple: 1.15 });
});
pageNum(s, 5);

/* ---------- 6 关键设计决策:方案对比与择优(郑晨曦 35 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "关键设计决策:列出备选方案,比较后择优",
  "对应“现场论证”:每个设计点都说清 备选 → 选择 → 理由 → 效果");
s.addText("设计点", { x: M + 0.2, y: 1.4, w: 2.6, h: 0.3, fontSize: 11.5, bold: true, fontFace: F, color: C.mut, margin: 0 });
s.addText("备选方案", { x: M + 3.1, y: 1.4, w: 3.7, h: 0.3, fontSize: 11.5, bold: true, fontFace: F, color: C.mut, margin: 0 });
s.addText("我们的选择与理由", { x: M + 7.0, y: 1.4, w: 5.2, h: 0.3, fontSize: 11.5, bold: true, fontFace: F, color: C.mut, margin: 0 });
const decisions = [
  ["撤销 / 重做", "命令模式(每种编辑成对写反操作)\n增量差异记录(与数据模型强耦合)",
    [{ text: "JSON 快照压栈", options: { bold: true, color: C.acc } }, { text: ":快照即完整状态,撤销重做天然一致;栈深 100 步,画布交互测试验证" }]],
  ["电气网络归并", "引脚直接记录网络号(删线后失效)\n图遍历求连通分量(两处重复实现)",
    [{ text: "并查集", options: { bold: true, color: C.acc } }, { text: ":连线拐点与引脚扇出统一为“合并”;网表构建与导出用同一套算法" }]],
  ["组合逻辑仿真", "事件驱动增量传播(依赖图+事件队列)\n迭代传播至稳定(有组合环不收敛)",
    [{ text: "反向递归 + 记忆化", options: { bold: true, color: C.acc } }, { text: ":等价于按拓扑序求值,结果确定,防组合环死循环;真值表全覆盖验证" }]],
  ["gEDA 接入方式", "调用外部工具链 gschem + gsch2pcb\n经中间格式转换(多一层失真)",
    [{ text: "自研直接导出", options: { bold: true, color: C.acc } }, { text: ":满足“自研程序输出网表与初始布局”的任务定标" }]],
];
decisions.forEach((d, i) => {
  const y = 1.75 + i * 1.3;
  card(s, M, y, 12.33, 1.12, i % 2 ? C.lite : "F5F8FB");
  s.addText(d[0], { x: M + 0.2, y: y + 0.16, w: 2.7, h: 0.8, fontSize: 16, bold: true, fontFace: F, color: C.pri, valign: "middle", margin: 0 });
  s.addText(d[1], { x: M + 3.1, y: y + 0.1, w: 3.75, h: 0.92, fontSize: 11, fontFace: F, color: C.mut, valign: "middle", margin: 0, lineSpacingMultiple: 1.1 });
  s.addText(d[2], { x: M + 7.0, y: y + 0.1, w: 5.2, h: 0.92, fontSize: 12, fontFace: F, color: C.txt, valign: "middle", margin: 0, lineSpacingMultiple: 1.1 });
});
s.addText("界面框架 wxWidgets 取自课程基础工具软件清单;渲染采用静态场景缓存 + 双缓冲。", { x: M, y: 7.0, w: 11.5, h: 0.3, fontSize: 11.5, fontFace: F, color: C.mut, margin: 0 });
pageNum(s, 6);

/* ---------- 7 任务5 定标与链路(王际超 35 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "任务 5 定标:接入 gEDA 开源 EDA 工具链",
  "老师《任务5分析.pdf》:自研原理图程序必须输出 .net 网表 + .pcb 初始布局,交给 pcb 布线制板");
const steps = ["MyEDA\n画原理图", "导出\n.net + .pcb", "pcb-rnd\n加载布局", "网表导入\n生成飞线", "自动布线\nAddRats+Route", "导出\nGerber/BOM"];
steps.forEach((t, i) => {
  const x = M + i * 2.12;
  card(s, x, 1.9, 1.92, 1.4, i === 4 ? "E6F4F1" : C.lite);
  s.addText(t, { x: x + 0.06, y: 1.96, w: 1.8, h: 1.28, fontSize: 12.5, bold: i === 4, fontFace: F,
    color: i === 4 ? C.acc : C.pri, align: "center", valign: "middle", margin: 0 });
  if (i < steps.length - 1) s.addText("→", { x: x + 1.9, y: 2.3, w: 0.25, h: 0.6, fontSize: 18, fontFace: F, color: C.mut, align: "center", margin: 0 });
});
s.addText([
  { text: "择优:自研程序直接导出,而非调用 gschem + gsch2pcb 外部工具链 —— 外部工具链不满足“自研程序输出”的定标", options: { bullet: bu(), breakLine: true } },
  { text: "批处理脚本与 GUI 菜单两条路径均实测走通,证据可复现", options: { bullet: bu(), breakLine: true } },
  { text: "GUI 真实操作复核归档:课程资料/任务5实机验证/", options: { bullet: bu() } },
], { x: M, y: 3.75, w: W - 2 * M, h: 1.6, fontSize: 14, fontFace: F, color: C.txt, margin: 0, paraSpaceAfter: 10 });
card(s, M, 5.55, 12.33, 1.0, "FFF4E5");
s.addText([
  { text: "一次误判的更正:", options: { bold: true } },
  { text: "曾把“自动布线报 stale”归因为工具缺陷 —— 真实原因是脚本漏了先生成飞线(AddRats);补齐后我方文件全部布通、0 短路,老师参考文件也不再报错。" },
], { x: M + 0.2, y: 5.62, w: 11.9, h: 0.85, fontSize: 13, fontFace: F, color: "8A4B08", valign: "middle", margin: 0 });
pageNum(s, 7);

/* ---------- 8 gEDA 导出实现(王际超 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "gEDA 导出实现:按真实工具样例逐字段逆向",
  "格式细节决定成败 —— 一次坐标量级误判(放大 100 倍)曾导致元件重叠、988 处短路,已按老师样例纠正");
const gpts = [
  ["封装模板", "门/触发器 → DIP14(脚距 100,焊盘直径 60)\n开关/灯 → SIP2(单列 2 脚)", "1,2=输入,3=输出,14=Vcc,7=GND"],
  ["功率网络自动补", "原理图不画电源,导出时自动生成 Vcc / GND 网络", "与老师样例 .net 行为一致"],
  ["初始布局", "按网格铺开元件(步距大于最大封装),加载后无需 Disperse", "Mark=元件原点,文字位=位号位置"],
  ["确定性", "网络名 unnamed_netN 顺序稳定,同电路重复导出逐字节一致", "便于与老师样例逐行比对"],
];
gpts.forEach((g, i) => {
  const x = M + (i % 2) * 6.3, y = 1.7 + Math.floor(i / 2) * 2.5;
  card(s, x, y, 6.0, 2.25, C.lite);
  s.addText(g[0], { x: x + 0.22, y: y + 0.16, w: 5.5, h: 0.45, fontSize: 16, bold: true, fontFace: F, color: C.pri, margin: 0 });
  s.addText(g[1], { x: x + 0.22, y: y + 0.68, w: 5.6, h: 1.0, fontSize: 12.5, fontFace: F, color: C.txt, margin: 0 });
  s.addText(g[2], { x: x + 0.22, y: y + 1.7, w: 5.6, h: 0.4, fontSize: 11, fontFace: F, color: C.mut, margin: 0 });
});
pageNum(s, 8);

/* ---------- 9 gEDA 实机验证(王际超 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "gEDA 实机验证:pcb-rnd 全网络自动布通",
  "pcb-rnd 3.1.4 (WSL Ubuntu) 实测全加器:10 个网络、20 条飞线全部布通 —— 脚本与 GUI 两条证据链,日志已归档");
imgBox(s, A("img_geda.png"), M, 1.6, 7.3, 4.9);
s.addText("全加器 .pcb + .net → 自动布线渲染(红色走线)", { x: M, y: 6.55, w: 7.3, h: 0.35, fontSize: 12, fontFace: F, color: C.mut, align: "center", margin: 0 });
const gv = [["20/20", "飞线布通"], ["0", "短路"], ["68", "段走线 / 0 过孔"], ["13", "个 Gerber 文件"]];
gv.forEach((g, i) => {
  const y = 1.75 + i * 1.2;
  card(s, 8.35, y, 4.45, 1.05, i === 0 ? "E6F4F1" : C.lite);
  s.addText(g[0], { x: 8.5, y: y + 0.1, w: 1.7, h: 0.85, fontSize: 30, bold: true, fontFace: F, color: i === 0 ? C.acc : C.pri, valign: "middle", margin: 0 });
  s.addText(g[1], { x: 10.3, y: y + 0.1, w: 2.4, h: 0.85, fontSize: 15, fontFace: F, color: C.txt, valign: "middle", margin: 0 });
});
pageNum(s, 9);

/* ---------- 10 KiCad 互操作(王际超 25 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "KiCad 互操作:推翻无效布线,重写为真实网络布线",
  "初版:走线全写同一网络号且穿过焊盘,DRC 不通过 → 改 Lee 网格迷宫布线器:读真实焊盘与网络号、自动避让");
imgBox(s, A("img_kicad.png"), M, 1.6, 7.3, 4.9);
s.addText("布线板顶视图(KiCad 10 实测)", { x: M, y: 6.55, w: 7.3, h: 0.35, fontSize: 12, fontFace: F, color: C.mut, align: "center", margin: 0 });
const kv = [
  ["110", "段走线,按 4 个网络正确分布(25/51/12/22)"],
  ["0", "DRC 错误 · 0 未连通项(kicad-cli pcb drc)"],
  ["0", "错误加载:网表导入 KiCad 无错误"],
];
kv.forEach((g, i) => {
  const y = 1.8 + i * 1.5;
  card(s, 8.35, y, 4.45, 1.3, C.lite);
  s.addText(g[0], { x: 8.55, y: y + 0.18, w: 1.5, h: 0.95, fontSize: 34, bold: true, fontFace: F, color: C.acc, valign: "middle", margin: 0 });
  s.addText(g[1], { x: 10.15, y: y + 0.14, w: 2.55, h: 1.05, fontSize: 12.5, fontFace: F, color: C.txt, valign: "middle", margin: 0 });
});
pageNum(s, 10);

/* ---------- 11 测试体系(杨谨淳 30 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "测试体系:227 项自动化检查,分层回归",
  "每次提交全部通过;新增功能必须附带测试 —— 分层覆盖算法、模块与界面渲染");
s.addChart(p.charts.BAR, [{
  name: "检查项数", labels: ["仿真与文件\n(test_sim)", "模块单元\n(test_modules)", "画布交互渲染\n(test_canvas)"],
  values: [89, 53, 85],
}], {
  x: M, y: 1.7, w: 7.4, h: 4.6, barDir: "col",
  chartColors: ["17457E", "1F6FB2", "0D9488"], varyColors: true,
  chartArea: { fill: { color: "FFFFFF" } },
  catAxisLabelColor: C.mut, valAxisLabelColor: C.mut, catAxisLabelFontFace: F, valAxisLabelFontFace: F,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelPosition: "outEnd", dataLabelColor: C.txt, dataLabelFontFace: F, dataLabelFontSize: 14,
  showLegend: false, valAxisMaxVal: 100,
});
s.addText([
  { text: "单元 → GUI 自动化 → 端到端 三层验证", options: { bullet: bu(), breakLine: true } },
  { text: "半加器真值表 00/01/10/11 全覆盖", options: { bullet: bu(), breakLine: true } },
  { text: "波形渲染 9 项:逐像素核对跳变沿", options: { bullet: bu(), breakLine: true } },
  { text: "真实工具实测:pcb-rnd 20/20 飞线布通\nKiCad DRC 0 错误", options: { bullet: bu() } },
], { x: 8.3, y: 2.1, w: 4.5, h: 3.6, fontSize: 13.5, fontFace: F, color: C.txt, margin: 0, paraSpaceAfter: 14 });
// 性能数字取自 docs/课程资料/性能实测/(Release 完整两轮中较慢一轮的中位数);大工程等边界写在讲稿 Q&A 里,被问到再展开
s.addText([
  { text: "性能实测(Release,两轮):", options: { bold: true, color: C.pri } },
  { text: "1000 个元件的工程打开加首屏 72 ms · 教学电路单次求值 1–6 微秒 · 300 万步长跑内存持平" },
], { x: M, y: 6.55, w: W - 2 * M, h: 0.36, fontSize: 12.5, fontFace: F, color: C.mut, margin: 0 });
pageNum(s, 11);

/* ---------- 12 困难与解决(杨谨淳 40 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "遇到的困难与解决:先列可选做法,再择优", "全部来自真实开发过程,以自动化测试 + 真实工具实测闭环定位");
const hard = [
  ["编辑状态跨模块泄漏", "新建工程后只读标志未复位 → 元件放置失败、波形崩溃", "各处补复位只是打补丁 → 收拢到新建/切换工程的统一入口,补回归测试"],
  ["波形窗口不显示/错画", "绘制事件未绑定 + 遮挡面板 + 跳变沿分段错误", "逐处定位修复:绑定 Paint、移除遮挡、重写方波分段;9 项渲染测试 + 像素级核对"],
  ["gEDA 布线误判", "报 stale 被误归因为工具缺陷;可选:退回人工演示 / 只留 KiCad / 系统性复测", "选复测:定位漏 AddRats;补齐后我方文件全部布通、0 短路,老师参考文件也不再报错"],
  ["KiCad 布线无效", "初版走线全写同一网络号且穿焊盘,未过 DRC", "改 Lee 网格布线器:真实网络号 + 避让 + 补板框,DRC 0 错误;手工布线不可复现,不采用"],
];
hard.forEach((hh, i) => {
  const y = 1.5 + i * 1.36;
  card(s, M, y, 12.33, 1.18, i % 2 ? C.lite : "F5F8FB");
  s.addText(hh[0], { x: M + 0.2, y: y + 0.12, w: 2.6, h: 0.95, fontSize: 14.5, bold: true, fontFace: F, color: C.pri, valign: "middle", margin: 0 });
  s.addText([{ text: "问题  ", options: { bold: true, color: "B45309" } }, { text: hh[1] }],
    { x: M + 3.0, y: y + 0.1, w: 4.8, h: 1.0, fontSize: 11.5, fontFace: F, color: C.txt, valign: "middle", margin: 0 });
  s.addText([{ text: "解决  ", options: { bold: true, color: C.acc } }, { text: hh[2] }],
    { x: M + 7.95, y: y + 0.1, w: 4.2, h: 1.0, fontSize: 11.5, fontFace: F, color: C.txt, valign: "middle", margin: 0 });
});
pageNum(s, 12);

/* ---------- 13 分工协作(丰鹏扬 25 秒) ---------- */
s = p.addSlide(); s.background = { color: C.white };
title(s, "分工协作:按模块划地盘,公共接口联集成", "core/ 数据模型全组共用;跨模块故障联合排查,集成以测试套件验收");
const team = [
  ["丰鹏扬", "A · 界面", "主窗口/菜单工具栏\n属性表联动\n自定义元件对话框\n波形窗口入口", "src/ui/"],
  ["郑晨曦", "B · 画布", "渲染/网格吸附\n直角连线/选择编辑\n快照式撤销重做\n双缓冲防闪烁", "src/editor/"],
  ["王际超", "C · 文件", "JSON 存档校验\n网表导出导入\nKiCad / gEDA 对接\n任务5 主实现", "src/file/"],
  ["杨谨淳", "D · 仿真", "按需求值仿真引擎\n227 项测试体系\n构建脚本/演示验证\n版本与证据汇总", "src/sim/ test/"],
];
team.forEach((t, i) => {
  const x = M + i * 3.13;
  card(s, x, 1.6, 2.93, 4.9, C.lite);
  s.addText(t[0], { x: x + 0.15, y: 1.8, w: 2.63, h: 0.55, fontSize: 20, bold: true, fontFace: F, color: C.pri, align: "center", margin: 0 });
  s.addText(t[1], { x: x + 0.15, y: 2.4, w: 2.63, h: 0.4, fontSize: 13, bold: true, fontFace: F, color: C.acc, align: "center", margin: 0 });
  s.addText(t[2], { x: x + 0.2, y: 2.95, w: 2.53, h: 2.3, fontSize: 11.5, fontFace: F, color: C.txt, margin: 0, lineSpacingMultiple: 1.15 });
  s.addText(t[3], { x: x + 0.15, y: 5.85, w: 2.63, h: 0.4, fontSize: 10.5, fontFace: F, color: C.mut, align: "center", margin: 0 });
});
pageNum(s, 13);

/* ---------- 14 总结(丰鹏扬 35 秒,深底) ---------- */
s = p.addSlide(); s.background = { color: C.bg };
s.addText("总结", { x: 1.1, y: 0.9, w: 6, h: 0.8, fontSize: 36, bold: true, fontFace: F, color: C.white, margin: 0 });
s.addText([
  { text: "六个任务全部完成;任务 5(gEDA 定标)全链路实机验证", options: { bullet: bu(), breakLine: true, color: C.white } },
  { text: "227 项自动化测试全 PASS;KiCad DRC 0 错误;pcb-rnd 20/20 飞线布通", options: { bullet: bu(), breakLine: true, color: C.white } },
  { text: "分层架构 + 四个设计点的多方案择优 + 真实工具闭环验证", options: { bullet: bu(), breakLine: true, color: C.white } },
  { text: "证据可复现:verify_geda_pcb-rnd.sh / route_half_adder_kicad.py / 任务5实机验证归档", options: { bullet: bu(), color: C.white } },
], { x: 1.1, y: 1.9, w: 11, h: 2.2, fontSize: 16, fontFace: F, margin: 0, paraSpaceAfter: 12 });
card(s, 1.1, 4.3, 11.1, 0.95, "15385C");
s.addText("汇报口径:Gerber 已导出、布线通过设计规则检查 ≠ 已送厂制板验证", { x: 1.3, y: 4.42, w: 10.7, h: 0.7, fontSize: 15, bold: true, fontFace: F, color: "F5B14C", valign: "middle", margin: 0 });
s.addText("谢谢何中海老师的指导  ·  Q & A", { x: 1.1, y: 5.9, w: 11, h: 0.8, fontSize: 30, bold: true, fontFace: F, color: C.acc, margin: 0 });

p.writeFile({ fileName: OUT }).then(f => console.log("done:", f));
