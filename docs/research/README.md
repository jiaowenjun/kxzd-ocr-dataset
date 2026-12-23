# 武英殿本《康熙字典》数据集论文与综述

[第六版](v6/README.md)是当前双语草稿。两稿按主审终稿逐项修订，增补同址格框评测、分集与词表分析、字体聚类区间和原页校勘检索。独立复标与授权核验仍待完成。

| 论文版本 | 论文与源码 |
| --- | --- |
| 第六版 | [中文 PDF](v6/KXZD-v6-zh.pdf) · [英文 PDF](v6/KXZD-v6.pdf) · [逐条回应](v6/review/response.md) · [复算协议](v6/benchmark/protocol.md) |
| 第五版存档 | [中文 PDF](v5/KXZD-v5-zh.pdf) · [英文 PDF](v5/KXZD-v5.pdf) · [审稿回应](v5/review/response.md) |
| 第四版存档 | [英文 PDF](v4/KXZD-v4.pdf) · [中文 PDF](v4/KXZD-v4-zh.pdf) · [审稿回应](v4/review/response.md) · [基准与复核](v4/benchmark/README.md) · [实验包](v4/KXZD-benchmark-v4.zip) |
| 第三版存档 | [英文 PDF](v3/KXZD-v3.pdf) · [中文 PDF](v3/KXZD-v3-zh.pdf) · [英文源包](v3/KXZD-v3-arxiv.zip) · [中文源包](v3/KXZD-v3-zh-source.zip) · [统计与复核包](v3/KXZD-research-v3.zip) |
| 第二版存档 | [英文 PDF](v2/KXZD-v2.pdf) · [中文 PDF](v2/KXZD-v2-zh.pdf) · [修改意见](v2/feedback.md) |

第二版及第一版仍保留作历史存档。它们的实验与数字沿用各自的固定数据快照，不应与第三版 v0.0.2 统计混用。

| 论文版本 | 论文与文献综述 | 源码与实验 |
| --- | --- | --- |
| 第二版 | [英文主稿](v2/KXZD-v2.pdf) · [中文阅读版](v2/KXZD-v2-zh.pdf) · [专题综述](v2/KXZD-literature-review-v2-zh.pdf) | [英文源包](v2/KXZD-arxiv-v2.zip) · [中文源包](v2/KXZD-v2-zh-source.zip) · [综述与实验包](v2/KXZD-research-v2.zip) |
| 第一版存档 | [英文初稿](v1/KXZD-paper.pdf) · [中文阅读版](v1/KXZD-paper-zh.pdf) · [初版综述](v1/KXZD-literature-review-zh.pdf) | [英文源包](v1/KXZD-arxiv-source.zip) · [中文源包](v1/KXZD-paper-zh-source.zip) · [实验包](v1/KXZD-replication.zip) |

[修改意见](v2/feedback.md) · [论文大纲](v2/outline.md) · [修订历史](v2/revision-history.md) · [文献证据](v2/research/evidence.md) · [第二版实验说明](v2/research/README.md) · [第一版实验说明](v1/research/README.md)

## 数据与校验

第三版至第六版的页面基准均使用 v0.0.2 冻结数据（6,824 份单页标注）；第六版描述的当前数据发布为 v0.0.3，其清单和覆盖记录另行更新。第二版和第一版的实验仍研究各自记录的 v0.0.1 固定快照，历史数字不与第三版混用。当前工作版的[标注格式](../specs/kangxi-ocr-dataset-format.md)和[数据目录](../../data/README.md)是数据事实源。

从数据仓库根目录运行以下命令，可验证历史版本交付文件。第三版的统计脚本和输出在 [v3/research](v3/research/README.md)。v6 的复核脚本、逐页输出和预先冻结的复标抽样见 [v6 目录](v6/README.md)。无需下载扫描图即可运行图表复核；UCD 输入按协议提供。

```sh
(cd docs/research/v1 && shasum -a 256 -c ../v2/v1-SHA256SUMS)
(cd docs/research/v2 && shasum -a 256 -c SHA256SUMS)
(cd docs/research/v2/research && python3 check.py)
```

各版本目录中的 `paper/` 和 `paper-zh/` 分别保存英中文稿及图表，`research/` 保存综述源码、实验脚本和结果。
