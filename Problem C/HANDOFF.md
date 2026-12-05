# Problem C｜非洲企鹅叫声建模论文交接

更新：2026-12-05。问题一八项任务已完成并压缩；以下路径相对于 `Problem C/`。

## 当前版与恢复点

- 精简前 Git 版本 `a130458` 已核对存在于 GitHub；完整 Overleaf 项目 ZIP、主文件和旧 PDF 另存于 `D:\Computer_Homework\Shuxuejianmo-backups\`。ZIP 为 `overleaf-before-Q1-compression-a130458.zip`（已校验完整性及主文件内容）。
- 正文印刷页码由 5–11 改为 5–9（末页与下节共用）。图 1、图 2 在印刷页 6；仅保留两图之后的分页，避免 4.1.2 的第一段被整页图截断。表 1 描述统计、表 2 秩检验、表 3 分类表现、表 4 通信证据留正文。无需重新拟合。
- 附录 A（本次复核稿印刷页 11）对应 `paper/sections/q1_appendix.tex`，须放在附录环境中，不能接在 `q1_outline.tex` 的正文后。图 3（频率结构）和表 5（混淆矩阵）已移至该处。正文相关引用均自动编号。后面各节的旧版图表位置和页码只作历史记录，以此处为准。

本次将精简前 `a130458` 与精简后各节逐段对照。从原始 Data01 复核峰值频率四分位距（flat/mod/tv 约 139/622/617 Hz）、谐波分布及记录规则错例；从逐条留出预测复核森林总体与双声型识别的取舍。4.1.2 正文保留预测拍频与实测脉冲率（12/20），4.2 保留六个误判的共同条件及按日期验证的局限，4.3 保留包络排名反转和配对回放差异。4.4 保留类型与距离估计保真度的适用范围。Cliff’s δ 公式和森林参数在附录。当前问题一仍在印刷页 5–9；整份 PDF 13 个物理页，模板备忘录跨页。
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

本地 `paper/sections/q1_outline.tex` 对应在线标题结构。4.1 汇合任务 1、2、3、6；4.1.1 描述统计和可视化已有表图，4.1.2 已完成三组秩检验、脉冲率两组比较和探索性图。4.2 已完成任务 4、5。4.3 已完成任务 7。4.4 已完成任务 8，问题一的八项任务均已有正文。下一步是问题二的传播退化模型。

4.1.2 可复现文件：`code/q1_group_differences.py`、`results/Q1/group_differences.json`、`paper/sections/q1_group_differences.tex`、`paper/figures/q1_frequency_structure.pdf`。7 个指标经 Holm 校正后，仅 Fpeak 达到 0.05；Dunn 比较支持 flat 与另外两组的差异。表 2 和图 3 已写入 Overleaf 并核实图在 4.2 之前。表 1、表 2 均为加粗短标题加常规说明。4.1.2 先列峰值频率中位数差和 IQR，再报告 Dunn 与 Cliff’s δ；公式标签为 `eq:q1-cliffs-delta`。δ=0.41 指跨组配对的两种方向相差 41 个百分点，不是频率高 41%。未加入 PERMANOVA。

## 4.2 分类器及复核入口

主模型为 L2 正则多项逻辑回归；按 16 个录音日期逐日留出验证，逐条预测都来自未见过该日期的模型。六项共有指标的准确率 34.3%、宏 F1 0.296；加入 F02/PulseRate 记录标记后为 91.7%、0.928，显式记录规则（有 F02 → tv，否则有 PulseRate → mod，否则 → flat）为 94.4%、0.952。按同一日期折训练的随机森林替代了正文中的 SVM：六项 43/108，加入 Fpeak/F01 和 Q75−Q25 后 48/108，宏 F1 从 0.362 到 0.389，但 tv 正确数从 4/24 降至 3/24。不要把记录模式解释成纯声音分类能力。影响因素由逐项删除并重拟合后的宏 F1 降幅衡量，不作因果解释。脚本 `code/q1_classification.py`，冻结参数和结果 `results/Q1/classification.json`，逐条预测 `results/Q1/classification_oof.csv`，论文 `paper/sections/q1_classification.tex`。

## 4.3 通信功能与传播稳健性

英文正文 `paper/sections/q1_communication.tex`，复算脚本 `code/q1_communication.py`，冻结结果 `results/Q1/communication_evidence.json`（含 Data02–11 校验值）。表 5 在 Overleaf 论文印刷页 10，4.4 从下一页开始；本次编译 0 个错误、9 个警告。已从原始 CSV 独立复核 63 个中位数及表 5 全部数值。

按 `expID` 配对，自然叫声和对照的响应分别为 90/139 和 18/139（74 对仅自然声响应，2 对仅对照响应）。每种自然叫声均以发声比靠近常见。128、256 m 的两项谱相关均为 two-voice > modulated > flat；256 m 的包络则以 modulated 最高、two-voice 最低。按距离取非缺失观测的中位数，不当作识别概率。距离和试验条件未经调整，不作类型因果解释。4.4 可据此区分分类用记录标记、描述传播的相关指标与实际行为结局；正式衰减与行为模型留后续问题。

## 4.4 后续模型指标选择

正文 `paper/sections/q1_feature_selection.tex`。Fpeak 用于原始叫声比较；F02、PulseRate 仅在有实测值时解释，不向回放试次填类型均值。问题二用三类相关构建按类型和距离变化的保真度，保留分量曲线；问题三先用刺激类别与实测距离，控制情境、群大小及配对。仅在测距覆盖的自然声子集中，比较用预测保真度替代类型与距离关系的模型，不给对照赋零。这些是选定的后续建模方案，不是已拟合结果。

## 续做前的检查

1. 先读仓库根目录 `AGENTS.md` 并运行 `git status --short --branch`。交接时 `processed/Data01_clean.csv` 有既存未提交改动，题面与 `date/` 是未跟踪附件；不要还原或顺手提交。
2. 最近一次改图题的提交为 `346264b`。远端状态以接手时 Git 实查为准，不能根据 Overleaf 已更新就假定推送成功。
3. 若任务需要修改 Overleaf，使用用户授权的浏览器连接，重新确认项目及主文件，只改目标片段。重新编译后查看 PDF 中的图号、页码和错误数。仅做比较或建议时，不动在线稿。
4. 若用户要求继续做后续分析而非改句子，回到题面明确下一项交付；不要默认那句建议是前置任务。项目文件和在线论文优先于旧聊天摘要。
