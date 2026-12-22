# KXZD 论文第二版

本版讨论从半叶扫描图恢复可编辑的原页行款，识别模型除了读出正文还需保留哪些关系？

| 阅读或使用目的 | 材料 |
|---|---|
| 英文主稿，9 页 | [PDF](KXZD-v2.pdf) · [TeX](paper/main.tex) · [arXiv 源包](KXZD-arxiv-v2.zip) |
| 中文对照，9 页 | [PDF](KXZD-v2-zh.pdf) · [TeX](paper-zh/main.tex) · [中文源包](KXZD-v2-zh-source.zip) |
| 专题综述，5 页 | [PDF](KXZD-literature-review-v2-zh.pdf) · [TeX](research/review.tex) · [检索及证据索引](research/evidence.md) |
| 修订依据 | [完整意见](feedback.md) · [逐页大纲](outline.md) · [修订历史和逐条对照](revision-history.md) |
| 复核数字 | [实验说明](research/README.md) · [逐页结果](research/pages.csv) · [原图实验](research/probe.json) · [综述源码与实验包](KXZD-research-v2.zip) |
| 版本校验 | [本版文件摘要](SHA256SUMS) · [前版文件摘要](v1-SHA256SUMS) |

## 投稿和编译

英文稿署名 Jiao Wenjun，Independent Researcher，jwjzczy@163.com。英文源包只含根目录的 main.tex、references.tex 和四幅图，可独立编译。标题、摘要和联系信息见源稿。中文稿和独立综述另存，不放入英文投稿包。

本地分别在 paper、paper-zh 运行 `tectonic main.tex`，在 research 运行 `tectonic review.tex`。中文默认使用宋体与黑体，也提供 Fandol 回退。实验包保留综述需要的两个相对图路径，解压后在 research 目录编译。用 `python research/package.py` 可以从当前完整目录重建三个压缩包。原始数据和字体集合未随包重复分发。

本地完成编译和图表检查，未经 arXiv 平台编译或投稿。公开版标签存在初校、几何待核和版心缺标等限制。数据卡所列许可不能单独证明所有图像和字形的再使用权，公开投稿前仍需作者确认图版授权与投稿许可。
