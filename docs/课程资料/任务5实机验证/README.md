# 任务5 实机验证归档（2026-11-26 真实操作复核）

本目录是**用真实操作（GUI 菜单点击 + 真实 PCB 工具）端到端跑通老师任务5 链路**的原始证据，
不是单元测试的模拟。目的：证明 MyEDA 导出的 gEDA `.net`/`.pcb` 能被真实 pcb 软件
加载并**自动布线布通**。

## 一、操作步骤（全部真实点击/运行）

1. **启动 MyEDA**，打开 `examples/half_adder/half_adder.eda`（状态栏确认已加载）。
2. **文件(F) → 导出 gEDA 网表(G)...** → 保存对话框（类型自动选 `gEDA 网表 (*.net)`）→ 保存
   → 产出 `MyEDA菜单导出.net`。
3. **文件(F) → 导出 gEDA 初始布局(P)...** → 保存对话框（类型自动选 `gEDA PCB (*.pcb)`）→ 保存
   → 产出 `MyEDA菜单导出.pcb`。
4. 把这两个文件喂给 **pcb-rnd 3.1.4（WSL Ubuntu-24.04，真实工具）**，批处理执行：
   `LoadFrom(Netlist) → AddRats(AllRats, manhattan) → AutoRoute(AllRats) → SaveTo → Export(gerber)`。

## 二、实测结果

pcb-rnd 日志原文见 `pcb-rnd-run.log`，关键行：

```
I: Importing PCB netlist live.net
I: 8 of 8 nets successfully routed.
I: Total added wire length = 17.58800 in, 0 vias added
```

- **pcb-rnd 报告 8 of 8，全部自动布通**（网表 6 个网络：4 信号 + GND + Vcc；多引脚网络拆成两两连接的飞线后共 8 条，日志里的 nets 指飞线条数）
- **0 短路**（SHORT 警告计数 = 0）
- 27 段走线、0 过孔、**13 个 Gerber 文件**全层栈导出
- 布线结果板见 `pcb-rnd-routed.pcb`

## 三、文件清单

| 文件 | 来源 | 说明 |
|---|---|---|
| `MyEDA菜单导出.net` | MyEDA 菜单真实导出 | 半加器网表，6 网络（4 信号 + GND + Vcc），DIP14 自动补电源脚 |
| `MyEDA菜单导出.pcb` | MyEDA 菜单真实导出 | 6 元件初始布局（2 SW + XOR/AND 两颗 DIP14 + 2 LED），坐标老师样例量级、网格铺开 |
| `pcb-rnd-run.log` | pcb-rnd 实测日志 | 加载网表 → 自动布线 8/8 全通 → 导出 Gerber 的完整输出 |
| `pcb-rnd-routed.pcb` | pcb-rnd 布线结果 | 自动布线后的板子（含 27 段走线） |
| `pcb-rnd-script-run.log` | pcb-rnd 脚本复测日志 | 全加器样例：自动布线 20 of 20 全通 → 导出 Gerber 的完整输出（见第五节） |

## 四、口径

- 本验证证明：**导出格式正确 + 能被真实 pcb 工具加载并自动布线 + Gerber 可导出**。
- 不等于：已送厂制板 / 已做物理板验证（答辩口径守住"Gerber 已导出 ≠ 已制板"）。
- 可复现脚本（非 GUI，用仓库样例文件）：`tools/verify_geda_pcb-rnd.sh`，结果见第五节。

## 五、可复现脚本的复测结果（全加器样例）

用仓库样例 `examples/subcircuits/gEDA导出/full_adder.net`、`full_adder.pcb` 运行 `tools/verify_geda_pcb-rnd.sh`。
2026 年 12 月 9 日复跑，结果与 11 月 26 日一致。日志原文见 `pcb-rnd-script-run.log`，关键行：

```
I: 20 rat lines remaining
I: 20 of 20 nets successfully routed.
I: Total added wire length = 35.10800 in, 0 vias added
```

- 网表 10 个网络（8 个信号网络 + GND + Vcc），拆成 20 条飞线，pcb-rnd 报告 **20 of 20，全部布通**
- **0 短路**（SHORT 警告计数 = 0），68 段走线、0 过孔，导出 **13 个 Gerber 文件**
- 渲染图即报告和答辩 PPT 里的 `docs/images/screenshots/gEDA自动布线-全加器.png`
- 答辩材料统一口径：**“20/20 飞线布通”**，指这次全加器复测；界面导出半加器的复核是 8 of 8。两次结果不能拼成一组数字。
- 老师参考样例（`任务5参考-gEDA/样例文件/full_adder.net`、`full_adder.pcb`）用同一脚本复测：不再报 stale，pcb-rnd 报告 5 of 5，但伴随 **140 条短路警告**，只新增 4 段走线。原因是样例的初始布局把 U1、U2、U3 三个 DIP14 放在同一位置（220,100），要先摆开元件才能布线。**所以不能说“老师文件也布通了”**，只能说“补上 AddRats 后不再报错中止”。

## 六、12 月 12 日复跑（逐条核对材料时做的）

同一脚本在同一台机器上连续跑了四组，原始 pcb-rnd 输出、KiCad 的 DRC 报告和汇总都归档在 `复跑-20261212/`：

| 输入 | 短路警告 | 布通 | 走线 | 说明 |
|---|---|---|---|---|
| 我方全加器（仓库样例） | 0 | 20 of 20 | 68 段、0 过孔、13 个 Gerber | 与 11 月 26 日、12 月 9 日一致 |
| 界面导出的半加器 | 0 | 8 of 8 | 27 段、0 过孔、13 个 Gerber | 与 11 月 26 日一致 |
| 老师参考样例 | 140 | 5 of 5 | 4 段 | 三个元件叠在同一位置，不能说“布通” |
| 早期放大 100 倍的导出版本（提交 `53b567f`） | 988 | 未完成 | 0 段 | PPT 里“988 处短路”的出处 |

KiCad：`kicad-cli 10.0.8 pcb drc` 检查 `docs/images/screenshots/routed_half_adder.kicad_pcb`，0 错误、0 未连通；另有 8 条警告（2 条丝印层重叠、6 条本机缺封装库），都不是电气错误。走线 110 段，按网络 25 / 51 / 12 / 22 段。
