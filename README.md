# 《康熙字典》OCR 数据集

《康熙字典》武英殿本 OCR 数据集提供原始扫描图、页级 OCR 转写、字格位置和版面标注，适合古籍 OCR、版面分析、异体字研究和数字化阅读项目使用。

### 第 312 页标注示例

下图来自 `kxzd-dataset-viewer`。每张截图单独显示一类标注，点击图片可查看原尺寸。

<table>
  <tr>
    <td align="center"><a href="docs/images/page-0312-large-glyph.png"><img src="docs/images/page-0312-large-glyph.png" alt="第 312 页大字标注" width="220"></a><br>大字</td>
    <td align="center"><a href="docs/images/page-0312-small-glyph.png"><img src="docs/images/page-0312-small-glyph.png" alt="第 312 页小字标注" width="220"></a><br>小字</td>
    <td align="center"><a href="docs/images/page-0312-title.png"><img src="docs/images/page-0312-title.png" alt="第 312 页书名标注" width="220"></a><br>书名</td>
  </tr>
</table>

更多标注类别及图层可在[在线查看器第 312 页](https://weimo.ink/kxzd-dataset/?page=312)交互查看。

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

以下为 v0.1.0 统计。13 个分集的扫描图均已逐页标注，详见[卷首核查记录](data/子集/README.md)与[页面内容规范](docs/specs/kangxi-ocr-dataset-format.md)。全书 7,658 份单页标注中，7,040 页有正文，618 页记录非正文页面内容。

| 项目 | 数量 |
| --- | ---: |
| 页目 | 7,738 |
| 原始扫描 JPG | 7,658 |
| 单页 JSON 标注 | 7,658 |
| 有正文的页 | 7,040 |
| 无正文的页面内容标注 | 618 |
| 有原图待标注页 | 0 |
| 无独立原图，跳过 | 80 |
| 有数据分集 | 13 |
| 字体 | 大字与合并版小字各 1 份 TTF，共 2 份 |

数据按子集、丑集、寅集、卯集、辰集、巳集、午集、未集、申集、酉集、戌集、亥集和補遺分集。備考目录已预留，当前没有纳入数据索引。

每个分集都是一个独立的数据单元。80 个页码没有独立原图，只保留目录和覆盖记录，不做 .gj 校对或 JSON 标注。

### 页面与文字统计

页目、扫描图和标注页数量按工作树分集清单和覆盖记录统计。页目是目录记录数，扫描页是实际有 JPG 的页，二者不相等。字符与 Unicode 汇总采用 KXZD v7 论文所复算的 v0.0.3 正文快照。v0.0.4 修订了六页转写，v0.0.5 沿用这批正文，v0.0.6 进一步校订五页正文并同步两页校注的来源摘要。v0.0.7 校订第 1390 页一字，并按第 4661 页原刻重描小字「⺝」。正文字符数按 Unicode 标量计数，包含多码位字符的每个码位；它不是字格数或印刷字形实例数。

| 指标 | 数量 | 口径 |
| --- | ---: | --- |
| 全部分集目录页目 | 7,738 | 13 个分集的完整目录记录 |
| 有原始扫描图的页 | 7,658 | JPG 文件数 |
| 有单页 JSON 标注的页 | 7,658 | 页状态均为初校，几何核验状态单独记录 |
| 正文占用字格 | 2,246,624 | v0.0.3 审计，大字格与小字格，不含显式空位 |
| 正文 Unicode 标量总数 | 2,248,370 | v0.0.3 审计，按读序展开后的字符码位数 |
| 正文不同 Unicode 标量 | 48,961 | v0.0.3 审计，去重后的码位数 |
| 具有统一表意文字属性的不同码位 | 48,656 | 按 Unicode 18.0.0 `Unified_Ideograph` 属性 |
| 统一表意文字属性覆盖率 | 47.70% | 48,656 / Unicode 18.0.0 的 101,997 个统一表意文字码位 |
| 不同私用区码位 | 189 | v0.0.3 审计，共出现 235 次，见下方说明 |

“Unicode 未收录字符数”不能由私用区字符数直接得出。189 个私用码位中，153 种有本地构形说明，36 种只有原页来源定位；私用区编码本身不证明对应字符没有 Unicode 正式编码。要研究未编码字形，请结合原图、页位、构形资料和 Unicode 字符数据库逐项核验。上述 Unicode 统计仅描述本数据集中已转写正文，不代表《康熙字典》全部字头或所有古籍的覆盖率。统计来源和复算材料见 [KXZD v7 论文与结果](docs/research/v7/README.md)。

## 标注内容

单页标注文件位于 data/<集名>/labels/annotations/kwyd-NNNNN.json。其中 NNNNN 是原书页码。

### 原始扫描图

每页尽量保留原始 JPG 字节，并在分集清单中记录图片路径、宽度、高度和 SHA-256。图片是定位标注的基础，也可以直接用于图像识别、版面分析和人工校对。

### OCR 转写

`transcription` 保存按古籍阅读顺序整理的正文。数据保留原有异体字、私用区字符、空格和换行。标点、鱼尾栏等内容按当前转写规则处理。

这部分适合以下任务。

- 训练或评估古籍 OCR
- 研究异体字、罕见字和 Unicode 扩展字
- 构建全文检索和数字校勘工具
- 生成可复制、可检索的古籍文本

### 无正文页

在 618 份无正文页标注中，396 页为空白叶，138 页有版框或界栏，40 页为前书衣，40 页为后书衣，1 页为扉页，2 页有藏印，1 页有其他残迹。区分纸面类别时读取 `page_content.kind`。封面题签、扉页题字和印记保存在 `page_content.elements`。

训练正文 OCR 时筛选有原图且 `transcription.strip()` 非空的页。抽取空白叶时只选 `blank_leaf`。第 293 页等空栏可保留空格和换行。仅凭 `first`、有无 JSON 或是否有正文，无法判断纸面是否空白。

### 字形和字格

glyphs 保存页面中的字形记录。每条记录包含字符、字形类别、字格 ID、来源行和语义关联。

- large 表示整格大字位，《等韻》部分整格字采用小字刻体
- small 表示正文小字位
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
| seams | 两列接缝中的独立文字、相邻列、起始行和逐字位置 |
| reading_order | 古籍从右向左、列内从上向下的阅读顺序 |

[3.0 候选文件与迁移附件](docs/specs/annotation-v3-migration.md)可在独立目录生成和核验。候选文件不随当前分集包发布。

单页基础格式保持 `kangxi-page-annotation/2.0`。卷首使用 [版面扩展 1.0](docs/specs/kangxi-ocr-dataset-format.md) 补充可变网格、同格排法和列缝文字。参见[第 195 页 JSON](data/子集/labels/annotations/kwyd-00195.json) 与 [JSON Schema](docs/specs/kangxi-page-layout-1.0.schema.json)。统计正文时按 `reading_order` 读取，另有 37 个列缝字独立保存在 `seams`。

卷首和各卷部首目录共 400 页具有[单页版式标注](docs/specs/kangxi-page-design-1.0.schema.json)。分区、校准、掌图、云纹和原刻字形由单页文档提供。

卷首和各卷部首目录共 400 页提供[内容框内部界栏线 1.0](docs/specs/kangxi-ocr-dataset-format.md#内容框内部界栏线-10)。`inner_rules` 同时记录原图墨迹和复刻位置，支持空栏、局部横竖线和分段留空。参见[第 254 页 JSON](data/子集/labels/annotations/kwyd-00254.json) 和[界栏线 Schema](docs/specs/kangxi-inner-rules-1.0.schema.json)。

可以直接打开[第 312 页在线查看器](https://weimo.ink/kxzd-dataset/?page=312)进行交互查看。

### 标注状态

v0.0.5 将 6,824 份单页标注的鱼尾栏状态（`annotation_status.fish_tail_column`）从 `unreviewed` 更新为 `human_verified`。后续新增的 216 页正文和 138 页空栏的鱼尾栏为 `unreviewed`。转写、版面和框线各有独立的核验状态。

- first 表示页转写状态已初校，无正文页按页面内容记录
- machine_proposal 表示机器生成的版面候选
- human_derived 表示来自人工整理的几何结果
- human_verified 表示对应的人工核验已经完成
- pending 表示该页等待处理
- coverage 中的 unannotated 表示该页尚无正式单页标注，几何对象的同名状态表示尚未定位
- blank 是旧覆盖清单状态，曾包含书衣和缺图页。当前空白叶按 `page_content.kind = "blank_leaf"` 识别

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

当前导出工具在 image、page_id、page、collection、text、has_annotation、transcription_status、layout_status 和 annotation_path 之外提供 page_kind。正文页为 body，其余类别按页面内容标注读取。已发布的旧版本可能没有此字段。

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
git checkout v0.1.0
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

## 配套字体

`fonts/` 提供两份武英殿刻体，大字为 `kxzd-wyd-large.ttf`，小字为 `kxzd-wyd-small.ttf`。小字覆盖全书标注中的小字、版心文字及校对补字。自 v0.0.8 起，数据集只收录合并版小字。三份小字宋体已迁至 `guji-ocr`。阅读或重排包含罕见字、扩展区字和项目私用码位的转写时，建议安装配套字体；否则系统可能显示缺字框，或由其他字体替代字形。字体负责显示，不是判断字符身份或校勘原图的证据。具体文件、覆盖说明和校验值见 [`fonts/README.md`](fonts/README.md) 与 [`fonts/SHA256SUMS`](fonts/SHA256SUMS)。字体的公开再分发许可仍待核验。

## 与数据集查看器的关系

数据仓库是扫描图、单页标注、分集清单和字体的维护来源。独立的 [`kxzd-dataset-viewer`](https://github.com/jiaowenjun/kxzd-dataset-viewer) 项目提供在线 Web 查看器及 macOS、Windows 客户端。查看器按数据仓库的目录和标注格式读取数据，联动显示原图、排版正文、OCR 转写和版面标注图层；它是浏览和下载入口，不是另一份标注源。可直接使用[在线查看器](https://weimo.ink/kxzd-dataset/?page=310)，或从 README 顶部的 GitHub/Gitee 链接获取客户端源码和说明。

## 版本和使用条件

最近发布版本是 [v0.1.0](VERSION)。该版补齐卷首及全书非正文页，增加特殊版式和页面内容标注，更新武英殿大字和小字。详见[更新记录](docs/changelog/v0.1.0.md)。

扫描图、转写标注和字体的公开再分发条件尚未完成核验，仓库记录为 unverified。使用前请核对来源和许可条件。该状态不构成内容可以自由再分发的声明。

论文与基准资料见 [KXZD v7 研究目录](docs/research/v7/README.md)。数据修订按[数据集版本更新流程规范](docs/standards/version-update.md)发布。

