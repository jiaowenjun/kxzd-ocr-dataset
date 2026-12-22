# 第二版检索与证据索引

核查日为 2026-12-19。编号与综述末尾的 [20 项资料](sources.tex) 一致。两篇论文使用其中 1 至 18。以下记录论点可追溯到的层次，包括全文、摘要、作者说明和规范。没有把格式支持的全部字段推断成某一语料实际标出的字段。

## 检索思路

本次在 OpenAlex 以 *historical Chinese books layout reconstruction OCR*、*ancient Chinese document layout analysis dataset OCR*（自 2024 年）、*Kangxi dictionary OCR historical*、*historical Chinese reading order dataset page* 为检索式。沿关键文献追到论文、作者仓库和规范，以 Crossref 复核部分 DOI。按与中文古籍雕版、行款、读序、书级转写、字种及图文互指的直接关系纳入代表工作。没有做穷尽式数据库检索。通用现代票据、非中文材料、仅讲图像增强者未作为主要比较对象。

| 编号 | 证据与入口 | 约束了哪项表述 |
|---|---|---|
| 1 | [Sturgeon 2021](https://doi.org/10.1093/llc/fqz046)，[书目与摘要](https://openalex.org/W2885159198) | 中国哲学书电子化计划结合转写、检索和阅读。此来源不证明该站某一条若何异文。 |
| 2 | TEI P5 的 [原始文献章](https://github.com/TEIC/TEI/blob/dev/P5/Source/Guidelines/en/PH-PrimarySources.xml)、[字符与字形章](https://github.com/TEIC/TEI/blob/dev/P5/Source/Guidelines/en/WD-NonStandardCharacters.xml) | 形如 facsimile、surface、zone、facs 和 g 的机制支持数字版本表达。 |
| 3 | [PAGE 2024-07-15 schema](https://github.com/PRImA-Research-Lab/PAGE-XML/blob/master/pagecontent/schema/pagecontent.xsd) | 可表达 ReadingOrder、TextLine、Glyph、TextEquiv、TextStyle。 |
| 4、5 | [Ma 等 2020](https://doi.org/10.1109/ICFHR2020.2020.00017) 题录和 [M5HisDoc 全文](https://proceedings.neurips.cc/paper_files/paper/2023/file/f7b424d242cc6bb7708cff241367334d-Paper-Datasets_and_Benchmarks.pdf) 的相关工作、数据来源、表 1 | MTHv2 的 3,199 图及任务据后者交叉引用。M5HisDoc 有退化对应图，选用过既有库的 300 和 700 张图。 |
| 6 | [SCUT-CAB 作者文档](https://github.com/HCIILAB/SCUT-CAB_Dataset_Release) 的 Logical / Physical Subsets 和 Reading order | 4 类物理、27 类逻辑、版心条与叶码已有先例，读序关注正文。 |
| 7 | [Bizais-Lillig 等 2024 全文](https://enc.hal.science/hal-04747196/document) §2.2、表 2 及读序结果 | 327 页，13,759 行。412 行中错 9 行，论文报告行级 97.81% 与页级 93%。原文自报百分比照引。 |
| 8 | [HisDoc1B 全文](https://www.nature.com/articles/s41597-025-04495-x)，摘要和 Data Records | 40,281 部，超过三百万图。书 ID、按序字符位置、转写与标点。 |
| 9 | [MegaHan97K 作者仓库](https://github.com/SCUT-DLVCLab/MegaHan97K)，概览和康熙例图 | 97,455 为全库类别数。已有《康熙字典》材料，不能以选书本身主张首创。 |
| 10 | [AncientDoc 全文](https://aclanthology.org/2026.findings-acl.1438.pdf)，摘要、§3.3 | 2,973 页，整页 OCR、白话翻译和三类问答。 |
| 11 | [EvaHan2026 综述全文](https://aclanthology.org/2026.lt4hala-1.23.pdf)，表 1 和 §5 | 文字与区域分任务评价，版面对象含文本、图像、书边、印章。 |
| 12 | [HisDoc-OCR 全文](https://aclanthology.org/2026.findings-acl.301.pdf)，§3.1 | 换行、块分隔、双行夹注括号是结构化转写的直接先例。 |
| 13 | [TongGuOCR 期刊版](https://doi.org/10.1038/s40494-026-03097-z) 和 [预印本 v3](https://arxiv.org/abs/2608.07917v3) | 已有局部块、罕见字扩表和行间位移。正式引用改用期刊 DOI。 |
| 14 | [Zhou 与 Shu 全文](https://aclanthology.org/2026.lt4hala-1.34.pdf)，题头、摘要和实验 | 依 PDF 题头署名顺序。mAP 0.2802、CER 0.0618 到 0.1100 只描述该实验。 |
| 15 | [高清数据](https://huggingface.co/datasets/jiaowenjun/kxzd/tree/f83e183c8ee1360be79618ed5f54e80218adfb8c)、[配套版本](https://github.com/jiaowenjun/kxzd-dataset/releases/tag/v0.0.1) | 本地 75 包中 JPEG 摘要和 JSON 字节与发行清单、解压标签逐一相符，见 [release.json](release.json)。 |
| 16、17 | [Unicode PropList](https://www.unicode.org/Public/17.0.0/ucd/PropList.txt)、[Blocks](https://www.unicode.org/Public/17.0.0/ucd/Blocks.txt)、[私用区规范](https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-23/) §23.5 | 分母取 Unified_Ideograph 属性集，包含兼容区中有该属性的 12 字。不能按整个码块宽度或字体字形数算。 |
| 18 | [乑](https://www.kangxizidian.com/kxhans/%E4%B9%91)、[事](https://www.kangxizidian.com/kxhans/%E4%BA%8B) 释文及考证 | 详见下方两项对读。 |
| 19、20 | [AAAI 2024 题录与摘要](https://api.crossref.org/works/10.1609/aaai.v38i21.30572) 和 [Ma 等 2025 出版页](https://link.springer.com/article/10.1007/s11042-025-20736-y) | 原图读序和按块排序两个研究方向。没有跨任务直接比较准确率。 |

## 两处对读

- [扫描页 349](https://jiaowenjun.github.io/kxzd-dataset/?page=349) 第二大字行，序号 48。網上版“乑”有“獨改作〈亻下从人人〉”。本版“獨攺作”后为一格，系统以 U+E701 表示。对读限定于构形说明及所指字形。
- [扫描页 362](https://jiaowenjun.github.io/kxzd-dataset/?page=362) 第二大字行，序号 70 至 73 是“書大禹謨”，74 至 81 是“三事正德利用後生”。網上版“事”正文为“六府三事允治”，考证列旧读并说明“謹照原文改爲六府三事允治”。网站明示校改，不算无意错录。
- 页内序号从零起算。原图坐标与字形逐项见 [examples.json](examples.json)。[用户提及的 CText 入口](https://ctext.org/kangxi-zidian/zh)本次返回 HTTP 403，未获取条文，因此不承担上述两例的证据功能。
