# 武英殿本《康熙字典》数据集论文与综述

[第二版](v2/README.md)为当前稿。英文稿用于投稿，中文稿供对照。论文研究同一半叶上的文字、阅读顺序、字格和圈框关系能否支持原页复原与版本核对。

| 论文版本 | 论文与文献综述 | 源码与实验 |
| --- | --- | --- |
| 第二版 | [英文主稿](v2/KXZD-v2.pdf) · [中文阅读版](v2/KXZD-v2-zh.pdf) · [专题综述](v2/KXZD-literature-review-v2-zh.pdf) | [英文源包](v2/KXZD-arxiv-v2.zip) · [中文源包](v2/KXZD-v2-zh-source.zip) · [综述与实验包](v2/KXZD-research-v2.zip) |
| 第一版存档 | [英文初稿](v1/KXZD-paper.pdf) · [中文阅读版](v1/KXZD-paper-zh.pdf) · [初版综述](v1/KXZD-literature-review-zh.pdf) | [英文源包](v1/KXZD-arxiv-source.zip) · [中文源包](v1/KXZD-paper-zh-source.zip) · [实验包](v1/KXZD-replication.zip) |

[修改意见](v2/feedback.md) · [论文大纲](v2/outline.md) · [修订历史](v2/revision-history.md) · [文献证据](v2/research/evidence.md) · [第二版实验说明](v2/research/README.md) · [第一版实验说明](v1/research/README.md)

## 数据与校验

两个稿件版本均研究 [v0.0.1 发布版](https://github.com/jiaowenjun/kxzd-dataset/releases/tag/v0.0.1)的 6,772 张半叶。高清原图已有[固定快照](https://huggingface.co/datasets/jiaowenjun/kxzd/tree/f83e183c8ee1360be79618ed5f54e80218adfb8c)。第一版中的发布计划保留写作当时的表述。复现实验使用论文指定的发行文件，当前工作版的[标注格式](../specs/kangxi-ocr-dataset-format.md)和[覆盖范围](../../labels/README.md)已有变化。

从数据仓库根目录运行以下命令，可验证两版交付文件并用逐页统计复核第二版结果。无需下载扫描图。

```sh
(cd docs/research/v1 && shasum -a 256 -c ../v2/v1-SHA256SUMS)
(cd docs/research/v2 && shasum -a 256 -c SHA256SUMS)
(cd docs/research/v2/research && python3 check.py)
```

两版目录中的 `paper/` 和 `paper-zh/` 分别保存英中文稿及图表，`research/` 保存综述源码、实验脚本和结果。
