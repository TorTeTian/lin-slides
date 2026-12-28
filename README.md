# Lin Slides · 科研报告幻灯片

用 Codex 准备组会、研究进展、开题和答辩。可以只调整现有 PPT 的排版，也可以根据讲稿和图表自动成稿，或与 Codex 逐块讨论、逐页制作。

**每页只讲清一个重点，让观众第一眼看到的内容正好支持它。** 例如，两组使用同一批样本，只有第三步的处理不同。讲可比性时突出“同一批样本”，讲方法差异时突出“第三步的处理”。

[下载离线手册](https://github.com/TorTeTian/lin-slides/releases/latest/download/lin-slides-handbook.html) · [下载 Skill 压缩包](https://github.com/TorTeTian/lin-slides/releases/latest/download/lin-slides.zip) · [16∶9 模板](https://github.com/TorTeTian/lin-slides/releases/latest/download/lin-slides-16x9.potx) · [4∶3 模板](https://github.com/TorTeTian/lin-slides/releases/latest/download/lin-slides-4x3.potx)

## 在 Codex 中安装

将下面这一行复制到 Codex 对话里。

```text
$skill-installer 请安装 https://github.com/TorTeTian/lin-slides/tree/main/skills/lin-slides
```

安装后，在下一条消息中输入 `$lin-slides` 和需求。若当前会话的列表尚未刷新，请新开会话。手动安装时，解压上方的 Skill 压缩包，把其中的 `lin-slides` 文件夹放到 `~/.codex/skills/` 下。如已设置 `CODEX_HOME`，则使用该目录里的 `skills/`。检查路径应为 `skills/lin-slides/SKILL.md`，避免多套一层目录。

## 选择工作方式

| 使用场景 | 可以直接复制的提示词 |
| --- | --- |
| 只调整风格 | `$lin-slides 只用风格。重排我上传的第 3 至 6 页。保留文字、图意和备注，检查字号、留白和每页最醒目的位置。` |
| 自动制作 | `$lin-slides 风格＋自动制作。按附件的讲稿、图表和数据做一份 12 分钟的中文组会报告。听众知道研究背景。请自行拆页，使用 16∶9 模板，逐页审阅后交付可编辑 PPT。` |
| 分块协作 | `$lin-slides 先和我梳理报告的研究问题和论证顺序。整体思路确定后，我每次提供一块材料，你来规划并制作对应的页面。` |
| 沿用自己的模板 | `$lin-slides 只用流程。保留我的模板和配色，根据讲稿与素材安排页序，逐页检查内容重点与视觉重点是否一致。` |
| 只审阅 | `$lin-slides 请从了解研究背景、尚不了解技术细节的导师视角审阅。逐页指出第一眼看到的内容、它能否支持结论，以及最需要改的一处。先不改文件。` |

自动制作需要详细思路、提纲、讲稿或旧版 PPT，以及可供使用的图表、数据或来源。一份信息完整的旧稿也可以同时提供这两类材料。[完整调用示例](skills/lin-slides/SKILL.md)覆盖七种常见情况。

## 版式与示例

两个比例的 PowerPoint 模板各含 20 个命名版式。中文用微软雅黑，西文与数字默认用 Arial。采用白底，标题、正文、图注、出处、页码和普通线条统一用纯黑 `#000000`。

**北大红 `#9E0000` 和正蓝 `#0000FF` 只用于强调与标注。** 如需对比两条曲线，可以用黑色实线与虚线区分，仅标出关键时刻的读数。用大小或粗细就能讲清楚时，整页可以保持黑白。保留原始影像和表达科学量的色标。

![研究设计与结果的六种宽屏版式，展示分布图、曲线、表格与公式的编排](skills/lin-slides/assets/atlas/B-16x9.png)

[问题与方法](skills/lin-slides/assets/atlas/A-16x9.png) · [研究设计与结果](skills/lin-slides/assets/atlas/B-16x9.png) · [时序与补充材料](skills/lin-slides/assets/atlas/C-16x9.png) · [全部版式与使用建议](skills/lin-slides/references/layouts.md)

下列连续页示例用空白占位符演示如何拆分材料。在 PowerPoint 的普通编辑视图中打开，即可看到各页预留的图文位置。

| 一块材料如何拆页 | 宽屏 | 标准 |
| --- | --- | --- |
| 方法与例外处理，2 页 | [16∶9](examples/sequence-1-16x9.pptx) | [4∶3](examples/sequence-1-4x3.pptx) |
| 样本、总体结果与明细，3 页 | [16∶9](examples/sequence-2-16x9.pptx) | [4∶3](examples/sequence-2-4x3.pptx) |
| 事件、长期变化与解释边界，3 页 | [16∶9](examples/sequence-3-16x9.pptx) | [4∶3](examples/sequence-3-4x3.pptx) |

个人制作的科研报告工具。A1 封面含北京大学标识，适用于相应校内场景。通用报告请选用不带校标的 D1 封面。模板不包含字体文件。

## 进一步使用

- [风格指南](skills/lin-slides/references/style.md)讲解字号、字体、图文比例、留白和视觉重点。
- [制作流程](skills/lin-slides/references/workflow.md)说明如何从已有材料自动成稿，以及如何分块协作。
- [逐页审读](skills/lin-slides/references/review.md)说明如何核查论证、数据口径与放映效果。
- [工具说明](skills/lin-slides/references/tools.md)介绍可选脚本。生成工作稿的 `starter.py` 使用 Python 3.9 及以上的标准库，分析导出图片的 `screen.py` 另需 Pillow 和 NumPy。阅读指南和直接使用模板均不需要运行脚本。
