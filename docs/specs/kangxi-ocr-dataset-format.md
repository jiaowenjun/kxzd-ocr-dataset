# 《康熙字典》OCR 单页标注格式 3.0

正式单页文件使用 `kangxi-page-annotation/3.0`。每张有独立扫描图的书页对应一份 UTF-8 JSON。读取一页只需该页主文件。完整字段、必填项和枚举见 [JSON Schema 2020-12](kangxi-page-annotation-3.0.schema.json)，跨对象约束由[语义校验器](../../tools/annotation_v3.py)检查。

## 文件与版本

从 [分集清单](collection-manifest.md) 解析 `data/<集名>/labels/annotations/kwyd-NNNNN.json`。页码是左补零的五位原书页码。`page_id`、`source.source_page` 和清单页目须一致。`view_id` 表示原图视图。`image.path` 相对于分集目录，宽、高和 SHA-256 必须与清单对应。

全书版本、分集版本、清单格式和单页格式独立编号。全书工作版本 `v1.0.0` 的 13 个分集自 `2.0.0` 起采用单页标注 3.0。全书 7,738 个页码中的 80 个没有独立原图，仅保留清单和 `labels/coverage.json` 记录。其余 7,658 页含 7,040 页正文和 618 页无正文页面。

## 从文字流取文

`units` 和 `gaps` 是两张以页内 ID 为键的表，键不能冲突。`units` 中每项代表一个可定位的文字单元，`text` 可以是多个码位。多码位组合保留在同一单元，`composition` 记录排法。`gaps` 只记录有证据的空位。对象键顺序和几何排序均不能决定读序。

`flows` 中 `id = "body"` 的流给出正文，其他流按各自 ID 读取。每个流按 `items` 顺序处理。

| 事件 | 取文结果 | 紧凑文本的码点偏移 |
| --- | --- | --- |
| `units` 的键 | 原样拼接 `text`，保留异体字、扩展区和私用区字符 | 按 Unicode 码点数推进 |
| `gaps` 的键 | 一个普通空格 | 不变 |
| `{"break":"line"}` | 一个 LF，包括末栏的换行 | 不变 |
| `{"skip":1}` | 默认跳过。回读列缝原稿占位时输出一个星号 | 不变 |

`read_flow` 返回原样文本和每个文字单元的紧凑码点半开区间。区间不计空格和换行，不能用作完整原稿的 UTF-16 下标。正文 OCR 样本可按 `read_flow(page)[0].strip()` 是否非空筛选。转写原文应保留首尾空白。

~~~python
# 从仓库根目录以 PYTHONPATH=tools 运行
from pathlib import Path
from annotation_v3 import loads, read_flow, validate

page = loads(Path("data/子集/labels/annotations/kwyd-00195.json").read_bytes())
validate(page)
text, spans = read_flow(page)
seams = [(flow["between"], read_flow(page, flow["id"])[0])
         for flow in page["flows"] if flow["role"] == "seam"]
assert [s for _, s in seams] == ["開", "口"]
~~~

[第 195 页](../../data/子集/labels/annotations/kwyd-00195.json)的两条列缝流分别关联右起第 4、5 栏及第 10、11 栏。`between.right` 与 `between.left` 引用相邻栏，`anchor.point` 给出格网上的位置。列缝中实际印出的字纳入文字检测，单独取文，不占用相邻栏的格位，也不影响正文偏移。

## 字格、文字与版面

| 对象 | 使用方法 |
| --- | --- |
| `layout.columns` 和 `layout.grid` | 读取实际栏序、栏宽和高度。`layout.register` 单独记录版心。混排页还要读取 `zones` 等版式数据 |
| `layout.runs` 和 `parallel_groups` | 小字行段按 `members` 关联文字和空位，行框有独立原图位置。并排关系按行段 ID 表示 |
| `anchor.kind` | `grid` 通过 `column` 和 `rect` 占格，`seam` 位于列缝，`free` 引用区域。仅对格内单元按所在栏宽计算整栏或半栏 |
| `style.face` | 字面大小独立于占格。显式字面优先，整格默认字面取 `layout.default_full_face` |
| `marks` | 圈记、书名框通过 `targets` 关联文字。带圈字只计一个文字实例。书名框分片保留分组和开口方向 |
| `frame` 和 `rules` | 外部版框与内容框内部界栏分层。内部横竖线由 `segments` 逐段表示，允许留空、断开和局部线 |
| `figures` 和 `replica.outline` | 掌图、云头等图饰与逐字原刻轮廓单独保存。图饰不能计作正文或原图墨迹分割真值 |
| `page_content` | 无正文页按 `kind` 区分空白叶、空栏、书衣、扉页、藏印或其他残迹。区域题字和印记见 `elements` |

[第 200 页](../../data/子集/labels/annotations/kwyd-00200.json)的左右两区栏数和行数不同。[第 202 页](../../data/子集/labels/annotations/kwyd-00202.json)有图饰及局部校准。[第 293 页](../../data/子集/labels/annotations/kwyd-00293.json)有空位和界栏，正文只有空格和换行。筛选空白叶应使用 `page_content.kind = "blank_leaf"`。

## 三种坐标和证据

1. `anchor` 表示逻辑占位。以格网为基准处理抬头、并排、接缝和组合字。不可用固定列数或页码推算版式。
2. `scan` 表示原图像素位置，原点在左上角，向右、向下为正。`xyxy` 是半开矩形，`polygon` 是轮廓点序，`polyline` 是折线。`extent` 说明是格位、估计列缝框、行、圈线等对象，`status` 说明质量。格位外接框不能替代 `ink`，未定位的圈线不能借用目标字框。
3. `replica` 表示复刻位置和路径。局部 `band_box` 和 `font_size_rows` 用于校准。界栏使用本层 `view_box` 和 `replica.line`，扫描图沿用 `scan.polyline`。图饰与原刻字形按各自画幅缩放。渲染、选区与点击命中应使用同一套变换。

## 状态与来源

`annotation_status` 分别记录转写、版面、框线和鱼尾栏审核状态。`first` 表示已初校。训练几何模型时须另查对象的定位状态。`coverage` 描述本页各层的覆盖程度，与分集缺页记录 `labels/coverage.json` 分开。

- `unknown` 表示缺少判断依据，`unannotated` 表示该层尚未标注。
- `partial` 表示仅能保证已列实例，`complete` 要有完整性证据。
- `explicit_none` 表示明确没有对象。未提供 `rules` 与明确给出空线段表含义不同。

`provenance.source_text_sha256` 指向源稿原始字节，`provenance.conversion.input_sha256` 指向本次转换的 2.0 输入。未证实的墨迹、组件和关系保持未标。

## 校验和迁移

[统一查询视图](../../tools/annotation_view.py)按 `schema_version` 读取两代文件。分集校验还会拒绝混用版本、断开的引用、页码和原图不符等问题。环境准备与命令见[校验流程](../guides/release-process.md)。

需要旧文件时，可从提交 `a97194a` 读取，或使用切换版本的主文件和本地附件逐字节还原。Git 只跟踪[迁移索引和报告](../../migrations/2.0-to-3.0/README.md)。详细操作见[迁移与验证](annotation-v3-migration.md)。旧字段解释见[历史 2.0 规范](kangxi-page-annotation-2.0.md)，设计依据见[改进提案](kangxi-page-annotation-3.0-proposal.md)。
