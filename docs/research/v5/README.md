# KXZD v5 论文工作稿

[英文 PDF](KXZD-v5.pdf) · [中文 PDF](KXZD-v5-zh.pdf) · [英文 LaTeX](paper/main.tex) · [中文 LaTeX](paper-zh/main.tex) · [论文大纲](outline.md)

[专家审稿原文](review/expert.md) · [作者补充说明](review/author.md) · [逐条回应](review/response.md)

[Benchmark 说明](benchmark/README.md) · [Benchmark protocol](benchmark/protocol.md) · [分层结果](results/stage-decomposition.json) · [候选格位组成](results/candidate-breakdown.json) · [页级分布分析](results/distribution.json) · [字体配对统计](results/font-stats.json)

## v5 的核心修改

- 把论文主线改为逻辑排版先行、物理版框和字格随后校准的两阶段复原。
- 将 Image alignment、Editable composition、Text reconstruction 和 Visual reconstruction 分开评价。
- 将 13.38% OCR 数字命名为 retrospective cached OCR evaluation，不称严格 held-out 模型结果。
- 明确一人标注、另一人审核，机器版框和字格经审核后才标记初校。`machine-proposed`、`human-reviewed`、`human-corrected` 和 `human-verified` 分开使用。
- 保留 411 页四边人工核验版框证据，不把提交历史解释为独立复标错误率。
- 新增 760 候选格位的组成、页面密度和框组复杂度相关分析，以及字体配对差值、页级 bootstrap 区间和配对检验。
- 将第 312、349、362 页案例放在 `Page-linked evidence for textual criticism` 主线下，说明排版还原与版本学对读的用途。

## 实测状态

两个扫描重建运行使用了 126 服务器的两张 TITAN Xp，种子 17 和 29。v5 重新执行 `evaluate.py` 和 `verify.py`，并执行 `stages.py` 与 `analyze_v5.py`。结果文件基于 v0.0.2 冻结标签和已有模型输出。训练面板是 400 页，不能解释成 5,421 页全量训练结果。

人工复标、119 页二次盲标错误率、跨版本测试和训练规模消融在本版本仍未完成，论文将它们列为限制或后续工作。扫描图、转写标注和字体的权利状态继续分别保留 `unverified` 说明。

## 编译

临时目录应位于 `/Volumes/GujiOCR-Work`。本稿已用 Tectonic 编译，PDF 输出位于本目录。源码包若需重编译，可在外置临时目录设置 `TMPDIR`、`TMP`、`TEMP` 和 `XDG_CACHE_HOME` 后运行 `tectonic -k -r 1 main.tex`。
