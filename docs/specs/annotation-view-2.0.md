# 单页标注 2.0 与 3.0 统一查询视图

正式存储使用[单页 3.0 规范](kangxi-ocr-dataset-format.md)。查询入口也可读[历史 2.0 文件](kangxi-page-annotation-2.0.md)。以下保留第一阶段的评估与对象映射。

两种输入使用相同的位置和属性条件。读取 3.0 时先执行专用校验，返回的位置记录是含 `anchor` 和 `scan` 的单元对象。

## 实施前的信息保留评估

**可以安全增加只读视图。直接以精简投影替换原文档仍有损失风险。** 保留原件，并用指向原记录的索引提供新查询，可以同时满足原有读者和新分类的需要。

| 原有信息 | 风险 | 本阶段做法 |
| --- | --- | --- |
| `glyphs`、`cells` 和单字区域 | 合并后旧格 ID、区域 ID 和独立修订可能失去回查入口 | 原记录全部保留。先检查双向关联，文字实例引用原字形及原格，大小只作为跨度条件 |
| `transcription`、`reading_order`、码点区间、原稿 UTF-16 范围 | 直接串接列缝会改变正文与引用位置，去空白会丢失行尾空格和换行 | 正文沿现有 ID 顺序读取，不重排原串。每个列缝组在独立流内查询，原组保留分段、占位符和左右栏 |
| 空格与校准位置 | 同一组连续空格可互换字面，无法从空格数量推断位置身份 | 保留原空格 ID、坐标和全文。校准过的空位仍在空位表 |
| 圈记、书名框片 | 仅保存带圈布尔值会丢失圈框和关系，合并框片会消除开口 | 保留所有标记、独立几何和状态，并按目标建立反向索引 |
| 行段、几何、版心、图饰、附属区域 | 用外接框替换独立行框、用复刻路径推算墨迹或将区域均分成字，都会改变证据含义 | 原样引用各层，未标和明确无线分开。题签等区域不计入逐字单元 |
| 来源、质量与未知扩展 | 只把 UI 识别的字段重新序列化，可能静默丢掉其他字段 | 查询没有写回通道，原始 JSON 为唯一数据源。界面使用的结构不得作为完整文档导出 |

查询结果本身无法恢复完整文件。正式迁移已将原始字节和 ID 对照保存在[本地独立附件](annotation-v3-migration.md)中，恢复时核对同页摘要。

## 查询约定

[Python 查询入口](../../tools/annotation_view.py)以单页 JSON 为输入，默认将正文和列缝分流输出。每行是一个单元的 JSON，包含页、单元 ID、文本、流、位置类别、属性和原位置记录。下面的命令在数据集仓库根目录运行。

```sh
var/venvs/annotation-v3/bin/python -B tools/annotation_view.py data/子集/labels/annotations/kwyd-00195.json --position seam
var/venvs/annotation-v3/bin/python -B tools/annotation_view.py data/子集/labels/annotations/kwyd-00362.json --position full --require circled --require combination
var/venvs/annotation-v3/bin/python -B tools/annotation_view.py data/子集/labels/annotations/kwyd-00284.json --flow body --require calibrated
```

- `--position` 可重复，取整栏宽 `full`、半栏宽 `half`、列缝 `seam` 的并集。省略时查所有位置。3.0 从所在栏矩形计算相对宽度。整栏宽与实际刻体、墨迹尺寸和语义角色分别处理。
- `--require` 可重复，每个条件都要满足。支持带圈 `circled`、同格组合 `combination`、独立符号 `symbol`、抬头 `raised` 和局部校准 `calibrated`。组合按原有排法或组合标志判定。符号限于《等韻》版式中的七个独立符号。局部校准按 `placements` 或 `calibrated` 对应的格位判定。
- `--flow` 选择 `body` 或某个原始列缝组 ID，如 `seam-04`。列缝单元的临时 ID 由该组 ID 与原组码点索引组成，只在当前快照内使用。
- Python 调用者可访问 `AnnotationView(document)` 的 `units`、`flows`、`gaps`、`marks`、`targets`、`runs`、`rules`、`figures`、`accessories` 及完整 `document`。仅建立索引，不深复制字典。调用者应将这些引用视作只读。输出顺序不能替代原始保空白转写。

| 界面组 | 查询内容 | 特别约束 |
| --- | --- | --- |
| 版面 | 内框线、界栏线、正文栏、小字行段、版心、显式空位 | 空位单独计数，不代表原图没有文字 |
| 文字 | 三种位置与五项属性 | 选中多个属性只描边一次，文字总开关可恢复所有位置 |
| 标记 | 圈线框、书名框 | 未标圈框时可查带圈目标，不复制格框充当圈框 |
| 图与附属区域 | 复刻图饰、原图题签与印记 | 复刻图饰无独立原图几何时不生成原图框 |

## 验证范围

对数据基线 `399cfff` 的 7,658 页逐页构建索引，比较构建前后文档的 JSON 序列化内容，核对正文流拼接与去空白转写，以及各列缝流与去掉占位符的组内原文。三项检查全部通过。索引共有 2,280,694 个文字单元，其中整栏宽 85,020 个、半栏宽 2,195,637 个、列缝字 37 个。另有 61,028 个显式空位、192,200 个小字行段和 244,072 条标记。

带圈 6,023 个、组合 2,061 个、符号 5,801 个、抬头 553 个、局部校准 520 个。这些条件可以重叠。校准计数只含文字，另有 79 个校准空位。该检查验证了视图未改变原内容，未评定原图定位精度或模型效果。

运行 `var/venvs/annotation-v3/bin/python -B tools/test_annotation_view.py` 可复核典型查询、独立圈框、显式空位、未知字段、缺失图层与引用错误。运行 `KXZD_AUDIT_ALL=1 var/venvs/annotation-v3/bin/python -B tools/test_annotation_view.py` 可对本地已安装的全部分集重做逐页检查并输出计数。
