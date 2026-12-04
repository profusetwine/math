# Problem C｜非洲企鹅叫声建模论文交接

更新：2026-12-04。当前节点：问题一已完成 4.1.1 描述统计和可视化、4.1.2 差异检验；**4.1.1 可视化段的四分位距改写只是建议，未获采用、未写入。** 下文路径相对于 `Problem C/`。

## 从哪里接手

| 要找什么 | 去哪里看 |
|---|---|
| 题目和原始材料 | `Problem C.pdf` 是题面；`date/`（确实叫 date）包含原始 CSV、R 脚本和补充材料。推进后续问题先核对题面。 |
| 清洗规则 | `processed/Data01_preprocessing.md`、`processed/Data02-11_preprocessing.md`；Data01 是声学测量，Data02 是回放实验，Data03–11 是传播退化。清洗文件在同目录。 |
| 问题一的数值 | `results/Q1/frozen_numbers.json` 是当前表图的数值依据；`results/Q1/descriptive_statistics.csv` 便于查看。交接时 Data01 工作副本的 SHA-256 与冻结记录一致。不要为了接手而重跑或覆盖数据。 |
| 表、图和生成代码 | `paper/sections/q1_descriptive.tex`、`paper/sections/q1_visualization.tex`；生成脚本是 `code/q1_descriptive.py` 和 `code/q1_visualize.py`。图文件在 `paper/figures/`。 |
| 在线论文 | 主文件为 Overleaf 的 `mcmthesis.tex`，第 4 节是直接写入主文件的，并非通过 `\input` 引用本地文件。**本地和在线不会自动同步。** 修改前以在线现有正文核对，保留用户可能新做的修改。 |

## 已完成，不必重做

- 上次编译核对：论文印刷页码第 5 页为 4.1 和表 1（均值 ± 样本标准差）；第 6 页为 4.1.1 的续页，含图 1 和图 2。两图共用一个浮动块，各有独立 `\caption` 与 `\label`。上次是 0 个错误、9 个警告；页码与警告数是当时的快照。
- 图 1 是 `q1_shared.pdf`（六个共有指标；标签 `fig:q1-shared`）；图 2 是 `q1_partial.pdf`（第二基频、脉冲率；标签 `fig:q1-partial`）。英文图题已加粗并检查过自动编号。相关性热图和 PCA 图只在本地，不是已插入的正文图，也不代表分类任务已完成。
- 用户偏好：中文沟通、英文 LaTeX 正文，行文简洁；保留表 1 原始字段名（例如 `F01`、`F02`、`Fpeak`）；指标及单位在纵轴，保留淡色原始散点，`n=0` 表示未观测。标题后的首段也要缩进，已有 `indentfirst`，不要重复加包或手工塞空格。

## 问题一的四块结构及进度

本地 `paper/sections/q1_outline.tex` 对应在线标题结构。4.1 汇合任务 1、2、3、6；4.1.1 描述统计和可视化已有表图，4.1.2 已完成三组秩检验、脉冲率两组比较和探索性图。下一步是 4.2 分类与关键判别因素。4.2 分类与关键判别因素（4、5）、4.3 通信功能与传播稳健性（7）、4.4 后续模型指标选择（8）目前仅有标题。

4.1.2 可复现文件：`code/q1_group_differences.py`、`results/Q1/group_differences.json`、`paper/sections/q1_group_differences.tex`、`paper/figures/q1_frequency_structure.pdf`。7 个指标经 Holm 校正后，仅 Fpeak 达到 0.05；Dunn 比较支持 flat 与另外两组的差异。表 2 和图 3 已写入 Overleaf 并核实图在 4.2 之前。4.1.2 中列出的 Fpeak 四分位距不等于替换了 4.1.1 的原句。

## 待定：4.1.1 可视化段哪一句要改？

定位 `\label{sec:q1-visual}` 后第一段，以 `Call durations overlap across all three types, but peak frequencies ...` 开头。用户上次问的是**哪一句**，没有要求执行替换。若用户确认采用，只替换这第一句；后面以 `Only two-voice calls ...` 开头的图 2 解读、两条图题和表格均不动。

建议稿（**尚未写入**）：

```latex
Call durations overlap across all three types. Peak frequency varied less among flat calls: the interquartile range was 139~Hz for flat calls, compared with 622~Hz for modulated calls and 617~Hz for two-voice calls (Figure~\ref{fig:q1-shared}c).
```

依据：冻结结果中 `Fpeak` 的 IQR 按 flat、mod、tv 排列为 138.75、621.75、616.75 Hz。不要从 IQR 大直接推出双峰，也不要把范本里的谐波比例或显著性检验当作本论文已经验证的结果。

## 续做前的检查

1. 先读仓库根目录 `AGENTS.md` 并运行 `git status --short --branch`。交接时 `processed/Data01_clean.csv` 有既存未提交改动，题面与 `date/` 是未跟踪附件；不要还原或顺手提交。
2. 最近一次改图题的提交为 `346264b`。远端状态以接手时 Git 实查为准，不能根据 Overleaf 已更新就假定推送成功。
3. 若任务需要修改 Overleaf，使用用户授权的浏览器连接，重新确认项目及主文件，只改目标片段。重新编译后查看 PDF 中的图号、页码和错误数。仅做比较或建议时，不动在线稿。
4. 若用户要求继续做后续分析而非改句子，回到题面明确下一项交付；不要默认那句建议是前置任务。项目文件和在线论文优先于旧聊天摘要。
