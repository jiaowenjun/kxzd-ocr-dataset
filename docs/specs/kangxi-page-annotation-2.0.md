# 康熙字典 OCR 单页标注格式 2.0（历史）

> **历史规范**　本页保留 2.0 的字段和语义，用于识别旧文件与还原迁移附件。现行格式见[单页标注规范](kangxi-ocr-dataset-format.md)。 本文中的单页示例路径在切换前的仓库 `a97194a` 下对应 2.0 文件，现工作树同一路径已升级。

单页基础格式为 `kangxi-page-annotation/2.0`。卷首和《等韻》使用可选的 `kangxi-page-layout/1.0` 版面扩展。[JSON Schema](kangxi-page-layout-1.0.schema.json) 以完整单页文档为输入，校验扩展及其依赖项。基础格式、版面扩展、分集版本和全书发布版本分别维护。

## 兼容性

2.0 已能表达不同列数、显式空位、圈注、同格多字和抬头。它的正文读序要求每个字形归属一列并占一个字格，无法直接表达两列共用的接缝字。旧导出器会漏掉这类文字。把接缝字插进正文会改变读序和后续字符偏移，把它写成圈注或书名框又会错误地要求一个正文目标字形。

本次保留顶层 `schema_version` 和所有原字段的含义。新增的 `seams`、`page_layout.grid`、`page_layout.rhyme`、`glyphs[].composition` 由 `page_layout.schema_version` 标识。支持扩展的读取器应按下面的顺序处理。

1. 检查顶层版本、页码、图像身份和坐标系。
2. 没有 `page_layout.schema_version` 的旧页按原 2.0 规则读取，无需迁移。缺省 `seams` 等同空数组。
3. 版本为 `kangxi-page-layout/1.0` 时读取网格和可选字段。未知扩展仍可读取基础正文和像素框。编辑时保留未知字段，无法保留时应停止写回。
4. 需要全部可见文字时另外遍历 `seams`，通过列 ID 和位置关联。仅做正文统计时沿用 `reading_order`。只实现固定八列的阅读器仍需适配特殊版面。

## 页码与文件

```text
data/<集名>/
├── manifest.json
├── images/<原始文件名>.jpg
└── labels/
    ├── coverage.json
    └── annotations/kwyd-NNNNN.json
```

原书页码对应 `source.source_page`、清单 `pages[].page` 和五位数 `page_id`。页 ID 必须与文件名一致。每页只能有单页 JSON 或一条覆盖记录。已确认无正文的页用 `page_content` 记录纸面内容。未核查或无独立原图的页保留在 `coverage.json`，不能由缺标注推断纸面空白。

有原图时 `view_id` 为 `original-scan`。此时 `image.path`、`width`、`height`、`sha256` 与所属分集清单逐项相同。图片相对于分集根解析，例如 `images/00_0098_R.jpg`。迁移只调整相对路径，保留原图字节、文件名、摘要和页 ID。不得写入本机绝对路径、工作目录、部署 URL 或旧站点分桶路径。另见[页面 ID](page-identity.md)和[分集清单](collection-manifest.md)。

## 基础字段与计数

| 字段 | 含义与约束 |
| --- | --- |
| `transcription` | 正文转写。按右至左的列序排列，每列从上到下，保留显式空格和换行。 |
| `reading_order` | 按序列出每个正文字形 ID 一次。拼接关联的 `glyphs[].text` 应等于去除空白的正文。 |
| `columns` | 正文大列为 `body-column`，`order` 从右起 0 开始，关联 `region_ids`。鱼尾栏为 `fish-tail-column`，不参与正文读序。 |
| `regions` | 大字区域或小字行段。通过 `column_id`、`glyph_ids` 关联列和字形。 |
| `cells` | 字格及像素位置。空位为 `empty: true`、`glyph_id: null`。空位参与排版，不能补成字符。 |
| `glyphs` | 字形通过 `cell_id`、`region_id`、`column_id` 定位。一个多码点字形仍占一个字格。 |
| `marks` | 圈注、书名框等通过 `target_glyph_ids` 指向正文。原刻的 ○、⊙、●、◐、◑、◒、◓ 本身可为正文字形。 |
| `inner_rules` | 可选。内容框中的横竖界栏，含原图折线与复刻位置。 |
| `frame_annotation`、`frame_edges` | 版框及人工边线，保留实际来源和核验状态。 |
| `layout_detection.fish_tail_column` | 鱼尾栏定位及版心原稿 `source_register`，独立于正文和列缝。 |
| `annotation_status` | 转写、版面几何、版框、边线及鱼尾栏分别记录状态。`first` 仅表示转写已初校。 |
| `provenance` | `source_text_sha256` 对原始 .gj 全部字节计算，包含空白、换行和列缝行。使用版面导出器或识别算法时，另记相应工具及配置摘要。 |

`glyphs[].text_span_cp` 是去空白正文中的 Unicode 码点区间，零起算，左闭右开。保留异体字、扩展区字符和私用码位。字形数、占用字格数与码点数须分别统计。接缝文字不进入这些正文偏移。

## 版面扩展 1.0

### 网格、字面和坐标

`page_layout.grid_profile` 保留原版式标识。声明版面扩展时必须给出 `page_layout.grid`，其中 `width` 和 `height` 是全页逻辑格宽高，`large_cell_width` 和 `large_cell_height` 是一个整格字占用的逻辑单位。第 195 页的 14 大列对应 28 个横向单位，每个整格字占 2 × 1。

- `grid_bbox` 使用逻辑坐标，左上为原点，向右和向下递增。列号按阅读方向从右起。先看各列的 `grid_bbox`，再解释列内位置。版框上方的抬头允许负纵坐标。
- `bbox_xyxy` 是原图像素框，格式为 `[x0, y0, x1, y1]`，左闭右开、上闭下开。倾斜版面可同时记录 `geometry.points` 多边形。扫描图定位优先使用实际像素几何。手掌图题字、云头小题、署款和职名页按印刷位置调整像素框，逻辑占格保留源稿位置。
- `size_class` 表示占格类别。`page_layout.rhyme.body_font` 为 `large` 或 `small`，表示《等韻》整格字默认刻体。行缝字、夹注与圈内字使用小字。圈内字仍由 `circled` 及圈注目标标明。
- 第 200 页右起 7 列占右半幅，每列 18 行。其余 4 列占左半幅，每列 16 行。全页网格高为 18，各列高度分别见列框，不能按 11 列等宽投影。

| `page_layout.rhyme.chart` | 版式 | 本批页码 |
| --- | --- | --- |
| `text` | 一般文字及分段列缝 | 190–192、201、227–243 |
| `sounds` | 十四列字母表 | 193–199 |
| `mixed` | 字母表与寄韻法左右混排 | 200 |
| `palm` | 掌图与题字 | 202 |
| `chapter` | 十九列章图 | 203–226 |
| `guide` | 等韻切音指南 | 244 |
| `table` | 十三列韵表，含版框上方的清浊符号 | 245–292 |
| `end` | 卷末界栏 | 第 293 页有 13 列空位，另有页面内容标注 |

`glyphs[].composition` 细分 `ligature: true` 的同格排法。`diagonal-rl` 先右上、后左下，`horizontal-rl` 先右后左，两者均有两个码点。`two-columns` 共三或四个码点，右列由上到下排前两个，余字排左列。旧页可省略排法。图表类型与文字位置可用于版面分析，掌图轮廓、云纹和界线的绘图路径不在文字标注范围内。

### 列缝文字

顶层 `seams` 按右至左的列序记录。每组对应 .gj 中紧跟前一列结束符的独立一行。每个字只在组内 `text` 保存一次，位置记录用码点下标引用。不得为列缝字创建正文列、字格、字形或读序项。

| 字段 | 约束 |
| --- | --- |
| `id` | 本页唯一的列缝 ID，不与读序 ID 混用。 |
| `right_column_id`、`left_column_id` | 指向相邻正文列。左列的 `order` 比右列大 1，右列左界与左列右界重合。 |
| `placement`、`start_row` | `run` 按从上起第几行放置，行号从 1 开始。`segments` 将全列等分，每段开头放一字，行号为 `null`。 |
| `text` | 去除竖线、行号和结束符的原文。星号 `*` 表示空位，参与位置计算，不生成字框。 |
| `source_range_utf16` | 在完整 .gj 原文中按 UTF-16 代码单元计数，零起算、左闭右开。包含竖线和结束符 `$`，不含换行。 |
| `items[].index_cp` | 在本组 `text` 中按 Unicode 码点从 0 起算。按位置递增，每个非空字对应一项。 |
| `items[].grid_anchor` | `[x, y]` 表示共享列界及字心的逻辑坐标。第 4 行单字的纵坐标为 3.5。 |
| `items[].bbox_xyxy`、`geometry_status` | 原图像素中的候选字框及独立几何状态。本批均为 `machine_proposal`，不能当作人工描定的墨迹边界。 |

[第 195 页](../../data/子集/labels/annotations/kwyd-00195.json) 的 `seams[0]` 对应 `|4:開$`。右侧为「疑◓牙業」列，左侧为「端○爹」列。

```json
{
  "id": "seam-04",
  "right_column_id": "col-04",
  "left_column_id": "col-05",
  "placement": "run",
  "text": "開",
  "start_row": 4,
  "source_range_utf16": [122, 127],
  "items": [
    {
      "index_cp": 0,
      "grid_anchor": [20, 3.5],
      "bbox_xyxy": [1323.319, 1070.608, 1403.638, 1150.927],
      "geometry_status": "machine_proposal"
    }
  ]
}
```

同页「口」在右起第 10、11 列之间。[第 199 页](../../data/子集/labels/annotations/kwyd-00199.json) 的第 4 行有三组列缝字，不能假设每页固定两组。[第 200 页](../../data/子集/labels/annotations/kwyd-00200.json) 的「韻」在右起第 2、3 列之间。

[第 191 页](../../data/子集/labels/annotations/kwyd-00191.json) 的 `|開合$` 分上下两段。[第 283 页](../../data/子集/labels/annotations/kwyd-00283.json) 的 `|13:開口呼$` 从第 13 行起连排三个小字。第 284 页右起第三列的「合口呼」本身占正文格，另两组独立列缝字才进入 `seams`。应按原稿结构识别，不能按字面去重。

## 单页版式、图饰和原刻字形 1.0

可选对象 `page_layout.design` 使用独立版本 `kangxi-page-design/1.0`。[JSON Schema](kangxi-page-design-1.0.schema.json) 的输入为完整单页文档。普通网格、扩展网格和空栏均可携带此对象。无该对象时按基础网格读取文字，省略图饰、轮廓和局部调整。书脑方向可取 `layout_detection.fish_tail_column.side` 或扫描图的半叶标识。页码只标识文档。

| 字段 | 含义 |
| --- | --- |
| `spine_side`、`profile` | 书脑在左或右，竖粗线在对侧。版式名称与 `grid_profile` 去掉版本后缀后相同。 |
| `zones[]` | 自右至左的全大字分区。每区宽度比例为 `share / Σshare`，再由 `bands` 列均分。各列高度按 `rows` 等分，`size` 为相对行高的字号。无分区时使用整页等宽网格。 |
| `placements[]` | 大字格的实际字位。每条包含 `band`、`row`、`box`、`size`。投影、选区、命中测试、裁片使用同一位置。 |
| `signature`、`roster`、`calibrated[]` | 署款行界和职名字心的原始测量参数。导出器将小字行内的每格（含空格）展开至 `calibrated`，字段同 `placements`。以逻辑格确定读序和分行，以实测框定位文字、命中、描边、选区和裁片。小字行框取行内各格的最小外接矩形。旧标注缺少校准值时沿用该格的逻辑框。 |
| `notes[]` | `text`、`side` 指明小注中叠排的部分。导出的半行位置已计入 `grid_bbox`。 |
| `illustrations[]` | 每个图饰含页内唯一 `id`、独立的 `view_box: [宽, 高]` 和绝对坐标路径 `path`。原点位于内容框左上角，向右、下递增。支持移动 `M x y`、直线 `L x y`、二次曲线 `Q cx cy x y`，仅描边。与界栏分层，不占读序。 |
| `forms[]` | `band`、`row`、`text` 同时匹配才在原字上绘制 `path`。坐标为 0～128 的整数。每条闭合轮廓以 M 紧接首个横坐标起笔，后续坐标对隐含直线，以 Z 闭合。多轮廓奇偶填充。选择、复制和检索使用原字。 |

`band` 从右起、`row` 从上起，均从 1 计。逻辑坐标 `grid_bbox = [x, y, r, b]` 对应 `band = grid.width / 2 - floor(x / 2)`、`row = y + 1`。局部 `box = [左, 上, 右, 下]` 横向为从本列左缘起的宽度比例，纵向为从内容框顶边起的分区行数。尺寸与位置独立于字格的逻辑占位。框线 `inner_rules` 与图饰都使用自己的画幅，不能再经过分区变换。

例如[混排页](../../data/子集/labels/annotations/kwyd-00200.json)使用等权的七列十八行、四列十六行两区。[云头下的三字](../../data/子集/labels/annotations/kwyd-00284.json)在第三列的两个行高内居中排入。图表字面使用已有的 `page_layout.rhyme`，同格排法使用 `glyphs[].composition`，接缝使用 `seams`。这些字段均与页号无关。

## 无正文页的页面内容扩展 1.0

通过原图确认本面无正文后，使用 `page_content.schema_version = "kangxi-page-content/1.0"`。该对象与版面扩展可同时出现。顶层版本及正文偏移规则不变。按[页面内容 Schema](kangxi-page-content-1.0.schema.json)校验完整文档，再检查页码、来源和坐标关联。

| `page_content.kind` | 页数 | 识别依据 |
| --- | ---: | --- |
| `blank_leaf` | 396 | 未见本面独立印文或实印版框。允许纸斑、装订痕和透印。 |
| `ruled_blank` | 138 | 有版框或界栏，正文栏为空。鱼尾、版心、透印不作为正文。 |
| `front_cover` | 40 | 前书衣题签，分别记录书名与分册题名。 |
| `back_cover` | 40 | 后书衣，可见装订线，无书名题签。 |
| `title_page` | 1 | 第 5 页御製扉页。 |
| `seal_leaf` | 2 | 第 6、7534 页有藏印或残印。 |
| `marked_leaf` | 1 | 第 1027 页有红黑残迹，无可辨连续文字。 |

- `page_content.note` 记录判断依据。`elements` 按阅读或观察顺序列出附属内容，`role` 取 `heading`、`title`、`volume`、`seal`、`stamp` 或 `print_fragment`。题字写入 `text`，未释读的印记为 `null`。候选区域的 `bbox_xyxy` 使用原图像素，`geometry_status` 为 `machine_proposal`。没有可靠定位时框为 `null`，状态为 `unannotated`。
- 有图页以分集原图为依据，`evidence.type` 为 `original-scan`。例见[第 2 页题签](../../data/子集/labels/annotations/kwyd-00002.json)、[第 5 页扉页](../../data/子集/labels/annotations/kwyd-00005.json)、[第 6 页藏印](../../data/子集/labels/annotations/kwyd-00006.json)。
- 无独立原图的 80 个页码只保留清单和覆盖记录，不做 .gj 校对和单页 JSON 标注，不以站点图或相邻书衣代替原图。
- 无正文页的 `glyphs`、`regions`、`marks`、`reading_order` 为空数组。`transcription` 去空白后为空。已有空列和显式空位可保留，例如[第 293 页](../../data/子集/labels/annotations/kwyd-00293.json)。没有正文网格时 `page_layout.grid_profile` 为 `none`。无正文页的附属内容不参与正文读序。
- 有独立原图的页在上游均为 `first`（已初校）。空叶分类和附属区域来自图像核查，不赋予人工终审或几何核验状态。读取原图先检查 `image` 是否非空。仅统计正文时按 `transcription.strip()` 非空筛选。

## 内容框内部界栏线 1.0

可选的顶层对象 `inner_rules` 由[界栏线 Schema](kangxi-inner-rules-1.0.schema.json)独立定版，可与版面扩展、无正文页标注并存。只记录分隔栏、行或表格的直线。内容框四边仍归 `frame_annotation`、`frame_edges`。鱼尾、书名框、字形笔画、掌图轮廓和曲线花饰均排除。线段不占字格，不改变读序、转写、选区和字数。

**为什么要有两套坐标**　扫描图会倾斜、弯曲，矩形框无法沿墨迹描线。按文字列推算又会漏掉空栏、半栏和跨行开口。每段保留一条原图中心折线和一条复刻直线，共用一个页内 ID，避免通过页码或文字内容猜测二者的对应关系。

下例节选自[第 254 页](../../data/子集/labels/annotations/kwyd-00254.json)，仅列出同一高度的两段横线。第 1 到第 2 个分界之间留空。

```json
{
  "inner_rules": {
    "schema_version": "kangxi-inner-rules/1.0",
    "coordinate_space": "original-image-pixels",
    "annotation_source": "algorithm",
    "status": "machine_proposal",
    "view_box": [13, 18],
    "segments": [
      {
        "id": "rule-h-04", "axis": "horizontal", "grid_line": [0, 14, 1, 14],
        "geometry": {"type": "polyline", "points": [[106.12, 2425.68], [220.36, 2424.49]]}
      },
      {
        "id": "rule-h-05", "axis": "horizontal", "grid_line": [2, 14, 13, 14],
        "geometry": {"type": "polyline", "points": [[335.72, 2424.14], [1632.33, 2417.59]]}
      }
    ]
  }
}
```

- 缺省整个对象表示未提供该层。`segments: []` 明确表示没有内部界栏，如第 8～27、193～199 页。两者均不绘制内部界栏。查看器按标注投影，无需页码表或文字列模板。
- `view_box: [W, H]` 是内容框自身的等距画幅，原点在左上角，向右、向下为正。复刻时将 `(x/W, y/H)` 线性映射到内容框。它独立于文字的 `page_layout.grid`，可用于无字页和混排页。如第 200 页用 8 × 16 画幅，四条竖线在 x = 1、2、3、4，勿再次套用文字列的变宽变换。
- `grid_line: [x1, y1, x2, y2]` 支持小数。`horizontal` 从左向右，0 < y1 = y2 < H，0 ≤ x1 < x2 ≤ W。`vertical` 从上向下，0 < x1 = x2 < W，0 ≤ y1 < y2 ≤ H。第 202 页的掌图下方有三条从 y = 8 开始的竖线。
- `geometry.points` 至少两个原图像素点，沿主轴严格递增，允许横向偏移。描画时保持开放，不闭合、不填充。交叉处保持线段连续，刻印留空处分段，褪色、磨损或被字遮挡不额外分段。同一直线的区间不得重叠，ID 在本层内唯一。
- `annotation_source` 可取 `algorithm` 或 `human`，`status` 可取 `machine_proposal`、`human_verified`、`human_corrected`。整层单独记录来源和核验状态，不能从正文或外框的校对状态推断。

首批覆盖卷首有内容框的 272 页及第 310 页起各卷已核对的 128 页部首目录。373 页有线，27 页无内部线。共 2,422 段竖线、298 段横线。先按原图核对逻辑跨度，再以内容框四角定位候选线，在窄带内追踪连续墨迹，按约 1 像素容差简化折线。像素位置均按算法提案保存。

上游 `.gj` 在正文末尾、鱼尾栏题记之前保存界栏。声明 `//%rules 1 13x18 algorithm machine_proposal` 对应版本、画幅、来源和状态。竖线写作 `//%V x y起 y止 ID 点列`，横线写作 `//%H y x起 x止 ID 点列`。点列中的每个 `x,y` 对应一个原图像素点。单独的声明导出空数组。重导时从源稿生成本层，源稿摘要覆盖指令原文。原图、版框或版面变化时应复核后再写入。

## 验证与迁移

1. 对单页 JSON 运行 [Draft 2020-12 扩展校验](kangxi-page-layout-1.0.schema.json)。它检查字段类型、必填项、版本依赖、排法及码点数量。含 `page_layout.design` 的文档需通过[单页版式 Schema](kangxi-page-design-1.0.schema.json)。含 `inner_rules` 的文档还须通过[界栏线 Schema](kangxi-inner-rules-1.0.schema.json)。含 `page_content` 的文档还须通过[页面内容 Schema](kangxi-page-content-1.0.schema.json)。
2. 在数据仓库运行 `python3 tools/check_collections.py --skip-image-hash --pages 191 195 199 200 283 284`，核对清单、覆盖、列引用、网格与像素范围。选页参数可替换为整批页码。
3. 对新导出的页再用 `tools/gj_updates.py` 中的 `normalize` 对照原稿摘要、列缝数量、UTF-16 位置和扫描图身份。仅比较摘要无法发现旧导出器曾遗漏的列缝。
4. 升级原有页须从对应 .gj 和原图重导，不能从正文反推列缝。保留未变化的人工核验结果。新增页从覆盖清单中逐一移除。详见[版本更新流程](../standards/version-update.md)和[子集本批记录](../../data/子集/README.md)。
