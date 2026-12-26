# 《康熙字典》OCR 数据集

《康熙字典》武英殿本 OCR 数据集提供原始扫描图、页级 OCR 转写、字格位置和版面标注，适合古籍 OCR、版面分析、异体字研究和数字化阅读项目使用。

## 项目入口

| 用途 | 入口 |
| --- | --- |
| 数据集维护，包含扫描原图、标注、分集清单、字体和版本历史 | [GitHub · kxzd-ocr-dataset](https://github.com/jiaowenjun/kxzd-ocr-dataset) |
| 数据集托管，提供预览和下载 | [Hugging Face](https://huggingface.co/datasets/jiaowenjun/kxzd-ocr)（国外访问）、[ModelScope](https://www.modelscope.cn/datasets/jiaowenjun/kxzd-ocr)（国内访问） |
| Web 查看器及 macOS、Windows 客户端源码 | [GitHub · kxzd-dataset-viewer](https://github.com/jiaowenjun/kxzd-dataset-viewer)（国外访问）、[Gitee · kxzd-dataset-viewer](https://gitee.com/jiaowenjun/kxzd-dataset-viewer)（国内访问） |
| 在线浏览原图、排版正文、OCR 文本和标注图层 | [康熙字典数据集查看器](https://weimo.ink/kxzd-dataset/?page=310) |

## 论文引用

Jiao, Wenjun (2026). *KXZD v7: A Page-Linked Dataset for Hierarchical Reconstruction of the Kangxi Dictionary*. Zenodo. [记录](https://zenodo.org/records/25557155) · [概念 DOI 10.5281/zenodo.25557154](https://doi.org/10.5281/zenodo.25557154) · [v7 版本 DOI 10.5281/zenodo.25557155](https://doi.org/10.5281/zenodo.25557155)

## 数据集概况

当前 v0.0.4 包含以下内容。

| 项目 | 数量 |
| --- | ---: |
| 页目 | 7,738 |
| 原始扫描 JPG | 7,658 |
| 单页 JSON 标注 | 6,824 |
| 人工确认空白页 | 655 |
| 有数据分集 | 13 |
| 字体 | 7 份 TTF |

数据按子集、丑集、寅集、卯集、辰集、巳集、午集、未集、申集、酉集、戌集、亥集和補遺分集。備考目录已预留，当前没有纳入数据索引。

每个分集都是一个独立的数据单元。分集清单保留完整页目，因此缺少扫描图或正式标注的页也能被准确识别。

## 标注内容

单页标注文件位于 data/<集名>/labels/annotations/kwyd-NNNNN.json。其中 NNNNN 是原书页码。

### 原始扫描图

每页尽量保留原始 JPG 字节，并在分集清单中记录图片路径、宽度、高度和 SHA-256。图片是定位标注的基础，也可以直接用于图像识别、版面分析和人工校对。

### OCR 转写

transcription 保存按古籍阅读顺序整理的正文。数据保留原有异体字、私用区字符、空格和换行。标点、鱼尾栏等内容按当前转写规则处理。

这部分适合以下任务。

- 训练或评估古籍 OCR
- 研究异体字、罕见字和 Unicode 扩展字
- 构建全文检索和数字校勘工具
- 生成可复制、可检索的古籍文本

### 字形和字格

glyphs 保存页面中的字形记录。每条记录包含字符、字形类别、字格 ID、来源行和语义关联。

- large 表示正文大字
- small 表示正文小字
- circled 表示带圈大字
- ligature 表示合字或需要作为整体处理的字形
- cells 保存字形对应的页面位置和网格位置

字形记录适合训练字符检测、字格检测、阅读顺序恢复和字符级 OCR 模型。

### 版面结构

页面标注还包含以下结构。

| 标注类别 | 作用 |
| --- | --- |
| frame_annotation | 书页版框和版心范围 |
| columns | 竖排正文大列 |
| regions | 大字区和小字区 |
| cells | 字格和字形位置 |
| marks | 书名框、圈注等特殊标记 |
| reading_order | 古籍从右向左、列内从上向下的阅读顺序 |

查看器可以独立显示这些图层。不同颜色用于区分版框、正文列、大小字区域和书名标记。

![第 312 页原图与标注层示意](docs/images/viewer-annotation-example.png)

图中左侧是原始扫描图，右侧是根据同一页 JSON 标注绘制的查看器标注层示意。它用于帮助理解字段和图层，实际使用时请以仓库中的原图和 JSON 为准。也可以直接打开[第 312 页在线查看器](https://weimo.ink/kxzd-dataset/?page=312)进行交互查看。

### 标注状态

标注状态描述数据当前的校验程度，不等同于内容是否存在。

- first 表示初次转写
- machine_proposal 表示机器生成的版面候选
- human_derived 表示来自人工整理的几何结果
- human_verified 表示对应的人工核验已经完成
- pending 表示该页等待处理
- unannotated 表示该页尚无正式单页标注
- blank 表示该页尚无正式单页标注，且纸面已经人工确认为空白

pending 和 unannotated 不表示扫描页为空白。训练或评估时请根据自己的质量要求筛选状态。

## 应用场景

### 古籍 OCR

使用原图、转写文本、字格位置和阅读顺序训练整页 OCR、字符检测、文字识别和版面恢复模型。

### 古文字与异体字研究

数据保留传统字形、异体字、罕见字和 Unicode 扩展字符，可以用于字形检索、字形相似度研究、字库制作和字形识别评估。

### 版面分析

frame_annotation、columns、regions、cells 和 marks 提供从版框到字格的多层次几何信息，适合训练古籍版面检测和阅读顺序模型。

### 数字阅读和检索

转写正文可以支持全文搜索、页码导航、可复制文本和数字校勘。查看器展示了原图、排版正文、OCR 文本和标注层的联动方式。

### 数据质量研究

每页的来源摘要、图片摘要和标注状态可以用于构建可追溯的数据清洗、增量修订和模型评测流程。

## 下载和读取

在线平台提供原始 JPG、JSON、元数据和字体。平台预览行以有扫描图的页为基础，缺图页仍保留在分集 manifest.json 中。

### Hugging Face CLI

下载一个分集的原始文件。

~~~sh
hf download jiaowenjun/kxzd-ocr \
  --repo-type dataset \
  --include "data/子集/**" "fonts/**" \
  --local-dir ./kxzd-ocr
~~~

在 Python 中按分集读取。

~~~python
from datasets import load_dataset

dataset = load_dataset(
    "jiaowenjun/kxzd-ocr",
    "zi",
    split="train",
)
print(dataset[0].keys())
print(dataset[0]["page_id"], dataset[0]["text"])
~~~

每行通常包含 image、page_id、page、collection、text、has_annotation、transcription_status、layout_status 和 annotation_path。

### ModelScope CLI

下载一个分集的原始文件。

~~~sh
modelscope download \
  --dataset jiaowenjun/kxzd-ocr \
  --include "data/子集/**" "fonts/**" \
  --local_dir ./kxzd-ocr
~~~

Python 读取方式。

~~~python
from modelscope.msdatasets import MsDataset

dataset = MsDataset.load(
    "jiaowenjun/kxzd-ocr",
    subset_name="zi",
    split="train",
)
print(dataset[0])
~~~

ModelScope 的自动预览可能需要一段时间生成。直接下载的原始文件和仓库清单是数据内容的依据。

### GitHub 源仓库

GitHub 仓库保存完整源数据和版本历史。当前版本使用 Git 标签固定。

~~~sh
git clone --filter=blob:none --no-checkout \
  https://github.com/jiaowenjun/kxzd-ocr-dataset.git

cd kxzd-ocr-dataset
git sparse-checkout init --cone
git sparse-checkout set data/子集 fonts
git checkout v0.0.4
~~~

完整仓库约 13 GiB。只需要一个分集时建议使用稀疏检出或在线平台下载。GitHub Releases 从 v0.0.2 起不再发布新的数据 ZIP。

## 数据路径

一个分集的目录结构如下。

~~~text
data/子集/
├── manifest.json
├── images/
│   └── *.jpg
└── labels/
    ├── coverage.json
    └── annotations/
        └── kwyd-NNNNN.json
~~~

单页 JSON 中的 image.path 从分集根目录解析，例如 images/01_0006_L.jpg。不要把 data/子集/ 再拼接到这个字段前面。

格式细节见[单页标注格式](docs/specs/kangxi-ocr-dataset-format.md)、[分集清单规范](docs/specs/collection-manifest.md)和[多平台分工规范](docs/standards/distribution.md)。

## 版本和使用条件

当前版本是 [v0.0.4](VERSION)。页面、字体和平台数据按同一版本来源维护。

扫描图、转写标注和字体的公开再分发条件尚未完成核验，仓库记录为 unverified。使用前请核对来源和许可条件。该状态不构成内容可以自由再分发的声明。

论文与基准资料见 [KXZD v7 研究目录](docs/research/v7/README.md)。数据修订按[数据集版本更新流程规范](docs/standards/version-update.md)发布。

