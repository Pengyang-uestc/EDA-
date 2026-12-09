# 文档工具

开发、构建与运行按根目录 README 的 CMake 流程执行；本目录只放结课材料（报告、考核表、演示视频、答辩 PPT）的生成脚本。

## 结课材料生成（course_docs/）

Python 3，依赖：python-docx、matplotlib、Pillow、numpy、PyMuPDF、pywin32（调用本机 Word / PowerPoint），以及命令行里的 ffmpeg。

| 脚本 | 作用 | 用法 |
|---|---|---|
| `diagrams.py` | 画总结报告用的建模图，输出到 `docs/images/diagrams/` | `python -I tools/course_docs/diagrams.py` |
| `build_report.py` | 把《综设总结报告-初稿.md》填进学校的总结报告模板，生成 docx（保留模板样式与目录域） | 先把官方模板另存为 `tools/course_docs/summary_template.docx`（学校模板不入库），再 `python -I tools/course_docs/build_report.py` |
| `build_mid_report.py` | 生成中期报告 docx，并填写封面。正文 md 里用 `![图题](文件名)` 指定插图；插图在 `docs/images/midterm/`，取自项目组《软件工程与实践大作业》报告的图源 | `python -I build_mid_report.py <模板docx> <正文md> <输出docx> <插图目录>` |
| `fill_forms.py` | 预填中期考核表、成绩考核表里由学生填写的部分（分数、评语、签名留空；“所在系别”填学院全称，该专业方向下不设系） | `python -I fill_forms.py <模板目录> <输出目录>` |
| `md2docx.py` | 把课程资料的 md（标题、表格、引用块、列表）转成 docx，再用 `finalize_docx.py` 导出 PDF，方便在手机上看。讲稿的 docx / PDF 就是这样从 `结题答辩逐页讲稿.md` 生成的，改内容只改 md | `python -I tools/course_docs/md2docx.py <输入md> <输出docx>` |
| `fill_cover.py` | 预填《汇总材料总封面》（装订第一页）；模板用带下划线的制表符画线，填值时去掉制表符、靠补全角空格把横线补到原长 | `python -I fill_cover.py <模板docx> <输出docx>` |
| `finalize_docx.py` | 用本机 Word 更新目录页码 / 导出 PDF / 逐页统计 | `python -I finalize_docx.py <docx> toc`、`… <docx> pdf <out.pdf>`、`… <pdf> stats` |
| `pdf2png.py`、`sheet.py`、`render_ppt.py` | 目检辅助：PDF 转图、多图拼接、PowerPoint 逐页导出 PNG（不开窗口） | 见各脚本头部 |

经验：
- 官方模板的章末段落自带分节符，填充时要先摘下、填完挂回本节最后一段，否则分节符会被复制成很多份。
- 固定行距的段落会把内嵌图片裁成细条，图片段落要改成单倍行距。
- 考核表里“承担的主要工作”要控制在一行以内（不超过约 15 个汉字），写长了会把互评表从 3 页撑成 4 页。
- 总结报告的正文（含第四章的分工和四位成员的贡献段）以 md 为唯一内容来源；`build_report.py` 只另外插入第一章的建模图和第三章的截图，不要再往脚本里写正文段落，否则会和 md 里的重复。

## 演示视频

| 脚本 | 作用 | 用法 |
|---|---|---|
| `make_demo.py` | 把两段录屏剪成 30.9 秒演示视频：片头 → 电路 → F5 仿真（输入 11）→ 切换 10 / 00 / 01 / 11 → F7 波形 → 真值表片尾，自动加字幕 | `python -I make_demo.py <工作目录> <输出mp4> [源A 源B]` |
| `scan_src.py` | 相邻帧差分，列出录屏里画面发生变化的时刻，用来定剪辑点 | `python -I scan_src.py <mp4> <输出png 或 -> [t1 t2 …]` |
| `check_demo.py` | 成片检查：逐帧统计淡紫色浮层残留像素，并导出关键时刻的拼图 | `python -I check_demo.py <mp4> <输出png>` |

录屏命令（按窗口在屏幕上的位置抓桌面区域，原生分辨率）：

```
ffmpeg -f gdigrab -framerate 15 -offset_x 50 -offset_y 38 -video_size 1778x1190 -i desktop -t 150 ^
       -c:v libx264 -preset ultrafast -crf 16 -pix_fmt yuv420p segD.mp4
```

录制时踩过的坑：
1. **AI 桌面操作工具的“代理光标浮层”会入镜**。它在鼠标指针旁画一个淡紫色气泡，屏幕录制会把它一起录下来——它不是 MyEDA 的提示，也不是系统触控反馈。对策：每一步操作后把鼠标停到窗口最底部的状态栏右端，浮层就落在裁剪区（窗口上部 1000 像素）之外；`make_demo.py` 里另有一处是用同一帧的干净网格把落在空白处的浮层盖掉。
2. **屏幕区域录制录的是最前面的窗口**。MyEDA 被别的窗口挡住时，录到的是别的窗口；录制前要确认 MyEDA 在最前。
3. gdigrab 的 `title=` 模式在 150% 缩放的屏幕上画面比例不对，用 `offset_x / offset_y + video_size` 抓桌面区域。
4. ffmpeg 9 从文件读滤镜图要写 `-/filter_complex 文件`（`-filter_complex_script` 已移除）。
5. 波形窗口只显示最近约 65 步（仿真中每 500 ms 一步，点开关也会立即采样一次），F7 要在最后一次切换开关后约 30 秒内按下。
6. 每次点击后约 1.5 秒内，开关旁的浮层在淡入淡出，每个状态只取“变化 1.8 秒之后”的区间。

原始录屏不入库（体积大，且含操作过程画面）；成片在 `docs/课程资料/MyEDA演示视频.mp4`。

## 答辩 PPT

- `build_ppt8.js`：14 页 8 分钟版，第 3 页内嵌演示视频并用片头画面做封面。

  ```
  cd tools && npm install && node build_ppt8.js
  ```

  输出 `docs/课程资料/MyEDA结题答辩.pptx`；配图在 `tools/ppt_assets/`，视频取 `docs/课程资料/MyEDA演示视频.mp4`（可用环境变量 `MYEDA_VIDEO`、`MYEDA_PPTX` 改路径）。pptxgenjs 的 `cover` 必须是 base64 数据地址。
- `build_ppt.js`：上一版 15 页答辩 PPT 脚本，保留备查。

## 其他

- `merge_docs.py`：生成教程合集。
- `route_half_adder_kicad.py`、`verify_geda_pcb-rnd.sh`：任务 5 的 KiCad 布线与 pcb-rnd 实机验证脚本。
