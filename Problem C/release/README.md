# 非洲企鹅建模论文 · 2026-12-06 存档

`paper.pdf` 是本次 Overleaf 编译的成稿。`overleaf-source.zip` 是同一工程的原生导出，内含主文件、模板、参考文献和八张正文及附录用图。分析脚本、清洗数据及冻结结果位于仓库的 `code/`、`processed/` 和 `results/`。

## 恢复写作

在 Overleaf 中选择 **New Project → Upload Project**，上传 `overleaf-source.zip`，以 `mcmthesis.tex` 为主文件，选择 pdfLaTeX 并点击 **Recompile**。归档 PDF 使用 TeX Live 2026。文献由 biblatex/Biber 处理。

## 校验记录

- 在线终稿连续两次编译通过，Overleaf 日志列出 0 个错误、0 个警告和 0 条排版提示。两次生成的 25 页逐页渲染结果一致。引言为印刷页 3，图 2、表 1 和对应正文同在印刷页 7。
- 完整 ZIP 已校验 CRC、路径、模板和图文依赖。导出的主文件与在线编辑稿一致。正文和附录的 8 幅图、12 张编号表及 5 条文献编号均已核对。独立离线编译未测试。
- 第 7.3 节情景表保留一位小数。摘要和结论中的降幅按未舍入概率计算。四问中用于摘要的分类数、声学距离、配对响应数、低保真度子组计数、接触半径与概率降幅均已对照结果文件。
- `Data01_clean.csv` 使用问题一冻结时的字节版本。相较此前 Git 版本，108 个日期表示同一天，97 个时长的文本表示有别，最大数值差约为 4.60 × 10⁻¹⁴ 秒，其余列逐行一致。
- 首页的赛事抬头、选题、队号和标题保留模板值，留待提交前填写。

| 文件 | SHA-256 |
| --- | --- |
| `overleaf-source.zip` | `529cbab64f3dcf24cbf276ebc0849779109099d2b11b8cef65779831b4110252` |
| `paper.pdf` | `a5953f772e43f13a40144263ea7e22950fecf371df3cce0535538bbba2bc1de1` |
| `../processed/Data01_clean.csv` | `9275230f1b90453193d5d5f731e55a229ea49cc8b259318ce2bf0ee754ae1d5b` |
