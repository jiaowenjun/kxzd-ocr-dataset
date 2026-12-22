# 武英殿本《康熙字典》数据集论文与综述

[第四版](v4/README.md)是当前双语草稿。论文以可回查原页的多层标注与武英殿字体为中心，补入人工审核的证据、按分集留出的实测基准和三个版本对读实例。

| 论文版本 | 论文与源码 |
| --- | --- |
| 第四版 | [英文 PDF](v4/KXZD-v4.pdf) · [中文 PDF](v4/KXZD-v4-zh.pdf) · [审稿回应](v4/review/response.md) · [基准与复核](v4/benchmark/README.md) · [实验包](v4/KXZD-benchmark-v4.zip) |
| 第三版存档 | [英文 PDF](v3/KXZD-v3.pdf) · [中文 PDF](v3/KXZD-v3-zh.pdf) · [英文源包](v3/KXZD-v3-arxiv.zip) · [中文源包](v3/KXZD-v3-zh-source.zip) · [统计与复核包](v3/KXZD-research-v3.zip) |
| 第二版存档 | [英文 PDF](v2/KXZD-v2.pdf) · [中文 PDF](v2/KXZD-v2-zh.pdf) · [修改意见](v2/feedback.md) |

第二版及第一版仍保留作历史存档。它们的实验与数字沿用各自的固定数据快照，不应与第三版 v0.0.2 统计混用。

| 论文版本 | 论文与文献综述 | 源码与实验 |
| --- | --- | --- |
| 第二版 | [英文主稿](v2/KXZD-v2.pdf) · [中文阅读版](v2/KXZD-v2-zh.pdf) · [专题综述](v2/KXZD-literature-review-v2-zh.pdf) | [英文源包](v2/KXZD-arxiv-v2.zip) · [中文源包](v2/KXZD-v2-zh-source.zip) · [综述与实验包](v2/KXZD-research-v2.zip) |
| 第一版存档 | [英文初稿](v1/KXZD-paper.pdf) · [中文阅读版](v1/KXZD-paper-zh.pdf) · [初版综述](v1/KXZD-literature-review-zh.pdf) | [英文源包](v1/KXZD-arxiv-source.zip) · [中文源包](v1/KXZD-paper-zh-source.zip) · [实验包](v1/KXZD-replication.zip) |

[修改意见](v2/feedback.md) · [论文大纲](v2/outline.md) · [修订历史](v2/revision-history.md) · [文献证据](v2/research/evidence.md) · [第二版实验说明](v2/research/README.md) · [第一版实验说明](v1/research/README.md)

## 数据与校验

第三版与第四版统计冻结的 v0.0.2 数据，包含 6,824 份单页标注。第二版和第一版的实验仍研究各自记录的 v0.0.1 固定快照，历史数字不与第三版混用。当前工作版的[标注格式](../specs/kangxi-ocr-dataset-format.md)和[数据目录](../../data/README.md)是数据事实源。

从数据仓库根目录运行以下命令，可验证历史版本交付文件。第三版的统计脚本和输出在 [v3/research](v3/research/README.md)。无需下载扫描图即可复核结构统计。

```sh
(cd docs/research/v1 && shasum -a 256 -c ../v2/v1-SHA256SUMS)
(cd docs/research/v2 && shasum -a 256 -c SHA256SUMS)
(cd docs/research/v2/research && python3 check.py)
```

各版本目录中的 `paper/` 和 `paper-zh/` 分别保存英中文稿及图表，`research/` 保存综述源码、实验脚本和结果。
