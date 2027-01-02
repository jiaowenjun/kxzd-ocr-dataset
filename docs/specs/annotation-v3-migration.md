# 单页标注 3.0 迁移、附件与回转验证

[正式单页文件](kangxi-ocr-dataset-format.md)已由 2.0 切换到 3.0。`data/<集>/labels/annotations/kwyd-NNNNN.json` 是唯一的正式标注路径。主文件可独立用于 OCR、排版、定位和检索。需要追溯旧对象或恢复原始字节时再读取[迁移档案](../../migrations/2.0-to-3.0/README.md)。

- [3.0 主文件 Schema](kangxi-page-annotation-3.0.schema.json)与[独立读取及语义校验](../../tools/annotation_v3.py)只使用本页的 3.0 数据。Schema 采用 JSON Schema 2020-12。
- [源稿核对](../../tools/gj_layout_v3.mjs)使用 guji-ocr 的现有排版器。[转换器](../../tools/convert_v3.py)核对 2.0、源稿和版式。[差异检查与附件](../../tools/audit_v3.py)独立验证主文件的可用性和来源快照的可恢复性。
- [统一查询](../../tools/annotation_view.py)接受两种版本的单页文件。[命令行工具](../../tools/migrate_v3.py)可批量导出、复核、分流取文和单页恢复。[分集检查器](../../tools/check_collections.py)按分集版本校验，拒绝混用单页格式。

## 正式文件与候选目录

正式切换将 `manifest.jsonl`、`report.json` 和 `verification.json` 纳入仓库的 `migrations/2.0-to-3.0/`。同目录下的 `attachments/` 只在本地外置卷保留，Git 忽略目录及所有 `*.migration.json.gz` 文件。旧报告保留转换当时的分集清单摘要。`cutover.json` 另记切换前提交、切换后全书版本、分集版本及新清单、覆盖记录、Schema 和核验记录的摘要。正式目录没有重复的 `pages/` 副本。候选导出的差异清单为空。

下表说明重新从 2.0 导出时生成的工作文件。

| 相对于候选目录的路径 | 用途 |
| --- | --- |
| `pages/<集>/kwyd-NNNNN.json` | 独立的 `kangxi-page-annotation/3.0` 主文档，UTF-8，末尾换行 |
| `attachments/<集>/kwyd-NNNNN.migration.json.gz` | 同页迁移附件。按需解压阅读，正常查询主文档时不用加载 |
| `manifest.jsonl` | 每个成功页一行，记录分集、页 ID 和原图、源稿、2.0 文件、3.0 文件及附件的 SHA-256 |
| `differences.jsonl` | 逐页登记转换失败的页 ID、分集和原因。无差异时文件为空 |
| `report.json` | 记录输入清单摘要、无独立原图的排除页码、总数、分项统计、字节数、差异数和索引摘要 |

候选目录位于外置卷的 `var/` 下。全书转换使用 `data/catalog.json` 与各分集清单的范围。没有独立原图的 80 个页码仍只出现在清单与覆盖记录中。不存在单页占位文件或附件。无正文但有扫描图的页面要导出，题签、书衣、钤印、残迹和空栏可分别查询。

## 3.0 主文件的实现约定

字段含义以[单页规范](kangxi-ocr-dataset-format.md)为准。下面说明本次转换的映射约定。

### 身份与读序

1. 原字形 ID 沿用为 `units` 的键，显式空格沿用原空格 ID，二者不得冲突。列缝初始 ID 用原组 ID 与源组码点索引生成。原有行段、栏、标记、界栏和图饰沿用各自 ID。未有原 ID 的区域按角色和出现顺序初始化。跨版本比较必须同时持有页 ID、对象类型和输入摘要。本次导出没有定义后续编辑时按位置重排 ID 的规则。
2. `flows` 是唯一取文顺序。`body` 每个栏末输出一次换行，包括最后一栏。正文的空位输出一个普通空格。正文紧凑码点区间从零起算，空位与换行不推进偏移。原字、组合与私用区码位按原串保存，既不规范化也不拆分检测框。
3. 校对端按原稿生成每栏每个格的 ID、字符或留空、逻辑范围和排法。转换器逐格核对这些信息，随后比对完整保空白转写和每个 `text_span_cp`。相邻的相同空格也要逐个匹配。行段 `members` 保留有来源的空位。只有排版器给出并行关系且能解析到行段时才写 `parallel_groups`。
4. 每条列缝流的 `between` 指向相邻左右栏。`source.index_cp` 包括占位，`source_range_utf16` 以完整源稿为基串核对。`{"skip":1}` 恢复一个星号，读可见正文时不输出。列缝内容不参与正文偏移。仅有区域级转写的题签没有虚构的单字位置。
5. `read_flow(page, flow_id)` 返回保留空白的文本和按流排列的单元码点区间。选择列缝流并传 `placeholders=True` 可恢复占位符。`AnnotationView(page).select()` 则依次返回各流的可定位文字。位置条件取并集，属性条件取交集。3.0 按所在栏宽计算整栏与半栏，列缝用 `seam`，其他跨度保留原矩形。

### 位置、状态与证据

- `anchor` 只负责逻辑关系。`scan` 指向原图，保留位置类型、质量、原始多边形、矩形或折线。`replica` 记录复刻实位。校准框、字号和原刻字形依照栏、行和字形校验后绑定到单元或空位。原刻轮廓保留 128 × 128 画幅和奇偶填充。旧网格只有在明确声明普通武英殿版网格时才补齐 16 × 24 的基准尺寸。
- 小字行段保留独立行框。单字区域仅在与原格的引用、占格、几何和状态一致时折叠。圈记按目标表示，圈线未定位时不复制字格充当圈框。书名框保留分片、原组与开口方向。版框的人工边线、修订来源与原始点序分别保存。
- `rules` 的原图折线与复刻直线分别保留。界栏、掌图和云头的画幅各自独立。图饰路径不作为原图分割标签。未测量的墨迹层标为 `unannotated`，不得从字格框推断墨迹。
- `coverage` 中有记录但没有完整性证据的层保守标为 `partial`，范围由该层列出的实例与位置界定。未给出界栏层是 `unknown`，明确空段表是 `explicit_none`。声明无正文的页面仍可有显式空位、栏和界栏。`annotation_status` 保留各维度的原判断，不把「已初校」提升为坐标已核验。
- `provenance.conversion` 标识转换器版本和 2.0 输入文件摘要。主文档不依赖附件地址，不写旧版冗余表或回退用字段。表格关系、组件墨迹、跨修订 ID 继承等缺少足够证据的内容保持未标。

## 附件怎样保证不丢失 2.0 信息

每份附件是 gzip 压缩的 UTF-8 JSON，使用独立的 `kangxi-annotation-migration/1.0` 标识。选取完整的单页来源快照做恢复依据，可以保留字段缺省与显式空值的差别、原键序、数值拼写、行尾空白、独立外接框以及未来无法解释的来源记录。压缩成本与主文档分开统计。

| 附件字段 | 说明 |
| --- | --- |
| `page_id`、`source_sha256`、`candidate_sha256` | 将同页两个版本逐字节绑定。换页、换版或文件被改动都会使配对检查失败 |
| `id_map.identity` | 保持同一 ID 的对象类型对应表，包括字形、显式空位、行段、标记、列缝组、正文栏和版心 |
| `id_map.cells_to_units`、`regions_to_units` | 每个旧占用格或折叠区域对应的单元 ID 列表。目标使用数组，同一目标也可以被不同来源引用 |
| `id_map.seam_items` | 原组 ID 与原组码点位置到列缝单元 ID 的映射 |
| `source_json` | 2.0 文件完整 UTF-8 原文。恢复时直接编码该字符串，避免重新序列化带来的字节变化 |

### 哪些信息需要查附件

| 需要回答的问题 | 3.0 主文档可得到的内容 | 附件保留的原始细节 |
| --- | --- | --- |
| 旧字格或单字区域去了哪里 | `units` 直接给出文字、占格与扫描位置，空位单列在 `gaps` | `id_map` 可查原字格与单字区域 ID，`source_json` 可取原记录、旧分类、区域顺序和栏的 `region_ids` |
| 旧正文、读序和码点区间如何生成 | 从正文流与文字单元重建，迁移时逐项核对 | 原 `transcription`、`reading_order`、`text_span_cp` 以及文件里的转义与换行写法 |
| 为什么旧文件里同时有外接框和多边形 | 主文档保留原多边形。只有矩形证据时直接保存矩形 | 同时存在时，旧 `bbox_xyxy` 的独立数值、舍入方式所产生的差异可从快照读取 |
| 旧圈记里的逻辑格和来源字段去了哪里 | `marks` 保留圈记 ID、目标和独立圈线定位状态，目标字的占格可从 `anchor` 查询 | 原圈记的 `grid_bbox`、`column_id`、`source_overlay_id`，以及缺省、空值和旧扩展版本的原样记录 |

例如第 195 页旧字格 `cell-p0195-b0-l0-e2-g0` 与单字区域 `p0195-b0-l0-e2` 都指向单元 `p0195-b0-l0-e2-g0`。从 `id_map.cells_to_units` 和 `id_map.regions_to_units` 分别查找即可验证。列缝字用 `id_map.seam_items` 查找，索引按包含占位的原组码点位置计算。

恢复得到被冻结的旧输入。编辑后的 3.0 文件与旧附件摘要不同，程序会拒绝配对。将未来的新编辑反向生成 2.0 是另一个问题，尤其自由位置文字无法保证有相应旧版表示。

## 运行与验证

在已挂载工作卷上按[存储规范](../standards/data-storage.md)准备临时目录和缓存。示例从数据集仓库根目录运行。`KXZD_GUJI_ROOT` 设为同一批源稿所在的 guji-ocr 仓库绝对路径。源稿桥接使用与该工程一致、能直接加载 TypeScript 的 Node.js。Python 3.10 以上，专用校验依赖固定在 [requirements-v3.txt](../../tools/requirements-v3.txt)。已经配置在外置卷的虚拟环境可复用。

~~~sh
df -h . var tmp
export TMPDIR="$(mktemp -d "$PWD/tmp/migrate.XXXXXXXX")"
export TMP="$TMPDIR" TEMP="$TMPDIR" PIP_CACHE_DIR="$TMPDIR/pip-cache"
python3 -m venv var/venvs/annotation-v3
py=var/venvs/annotation-v3/bin/python
"$py" -m pip install -r tools/requirements-v3.txt
page=data/子集/labels/annotations/kwyd-00195.json
"$py" -B tools/migrate_v3.py read "$page" --flow seam-04
"$py" -B tools/annotation_view.py "$page" --position seam
~~~

完整克隆可以直接用 `git show "a97194a:$page"` 读取 2.0 原文。以下恢复与全量附件核验命令仅适用于保存本地附件的工作树。

~~~sh
side=migrations/2.0-to-3.0/attachments/子集/kwyd-00195.migration.json.gz
"$py" -B tools/migrate_v3.py restore "$page" "$side" "$TMPDIR/restored.json"
"$py" -B tools/check_migration.py --jobs 4
~~~

`check_migration.py` 校验切换快照的索引、报告、分集清单、正式文件与附件集合，逐页还原 2.0，重新检查两个版本的文字、几何和引用。可用 `--pages 195 200 284 293` 限定逐页比对范围。加 `--original-root "$old"` 可直接对照含有旧清单与旧标注的 2.0 工作树。后续校改应使用 `check_collections.py` 检查当前版本。复核首次迁移时，请检出切换时的主文件、Schema 与索引，并使用同批本地附件，避免将后来修订的页面与原附件混配。

### 从旧快照重新生成候选

准备包含原图的旧数据集工作树 `old` 和对应的 `KXZD_GUJI_ROOT`。原始分集数据可从 `a97194a` 取得。下列命令从支持两版的工具目录运行。输出必须位于外置卷的新目录。

~~~sh
export KXZD_GUJI_ROOT="${KXZD_GUJI_ROOT:?请先设置 guji-ocr 仓库绝对路径}"
KXZD_AUDIT_ALL=1 "$py" -B -m unittest discover -s tools
out=var/annotation-v3/candidate
"$py" -B tools/migrate_v3.py export "$out" --root "$old" --guji "$KXZD_GUJI_ROOT"
"$py" -B tools/migrate_v3.py verify "$out" --root "$old" --guji "$KXZD_GUJI_ROOT"
git show "a97194a:$page" | cmp - "$old/$page"
~~~

调试可在导出与复核两条命令同时追加 `--pages 5 195 200 202 284 293 362`。仅在已经对同一批原图完成全量摘要检查时使用 `--skip-image-hash`。此时路径、尺寸和清单摘要仍逐项核对。

`restore` 只创建新文件。`verify` 对照实际落盘的文件集合、逐页索引和摘要，重读源稿与冻结的 2.0 文件，再读回每页 3.0 主文件和附件。先核查主文件自身的读序、结构、引用、几何和查询结果，再检查附件能否恢复原文件的全部字节。不能用恢复成功替代主文档核对。

[固定样本清单](../../tools/annotation-v3-cases.json)锁定第六节的代表页及额外的原刻字形和人工边线页，保存输入摘要与完整 3.0 预期输出摘要。导出后的完整样本直接位于候选目录。修订数据后若摘要改变，应检查差异再重新固定。新增的[失败用例](../../tools/test_annotation_v3.py)涵盖冲突 ID、空位遗漏、列缝错栏、范围越界、错误分组、缺框却声明已核验、主文档几何被改动和附件错配。

缺失源稿、输入冲突或未知顶层扩展须复核。出现差异时命令返回非零状态。输入清单或源稿解析失败也可能在建立报告前终止。只有报告状态为 `passed`、差异文件为空且落盘复核完成的目录才可用于后续试读。正式切换和对外发布分别验收。

## 首批全书核验结果

本次以数据集仓库 `2937cba` 和 guji-ocr 仓库 `bb54daa04` 的源稿为基线。原图由 `check_collections.py` 单独全量计算摘要，导出和复核时复用同一批清单。完整工作副本与运行日志保留在外置卷，随仓库保存的文件见本文首节。该目录的 `verification.json` 记录原图核验、落盘复核、样本比对与测试日志的摘要。该文件是本次验证记录，常规导出只产生本文开头列出的文件。

| 核对项 | 结果 |
| --- | --- |
| 13 集、7,738 个页码 | 7,658 个独立扫描页各有一份主文件和一份附件。另 80 个页码没有独立原图，均已排除 |
| 主文件独立读取 | 逐页通过结构、语义、原稿、两版查询与几何对账。2,280,657 个正文单元与 24 组 37 个列缝单元各归其流 |
| 保留空白与版面结构 | 61,028 个显式空位、55,969 次换行、192,200 个小字行段、94,938 个并行组 |
| 非正文和绘图 | 618 页判为无正文，保留 92 个附属区域、7 个图饰、2,720 段界栏和 1,644 条版框边线 |
| 局部实位与标记 | 520 个文字和 79 个空位保留校准实位，371 个字保留原刻轮廓，244,072 条标记保留目标 |
| 逐字节恢复 | 7,658 份旧文档逐页相等。差异清单为空。另行导出的 20 页在单页索引中与全书批次逐项一致 |

原 2.0 单页文件共 2,756,431,543 字节。3.0 主文件共 926,017,750 字节，迁移附件共 207,164,401 字节，合计 1,133,182,151 字节，减少约 58.9%。不含原图、索引与日志。旧文件有缩进，新文件采用紧凑 JSON，附件另用 gzip 压缩，因此这一差额同时反映结构、排版和压缩的变化。

本次核验检查两代文件间的对应关系。未重新判定原图上的机器候选，也未据此提高定位质量等级或推断下游模型精度。切换后的复核记录见[工作版本说明](../changelog/v1.0.0.md)。
