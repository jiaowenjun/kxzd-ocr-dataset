# 2.0 → 3.0 迁移档案

本目录记录首次切换时 7,658 页标注的来源关系。正式 3.0 文件仍位于 `data/<集名>/labels/annotations/`，可以独立读取。

**逐页迁移附件仅在本地外置卷保留。** Git 跟踪本说明、逐页索引和核验报告。`attachments/` 与 `*.migration.json.gz` 已加入忽略规则，克隆仓库不会下载附件。

| 文件 | 保留的信息 |
| --- | --- |
| `attachments/<集名>/kwyd-NNNNN.migration.json.gz`（仅本地） | `kangxi-annotation-migration/1.0`，含完整 2.0 UTF-8 原文、旧 ID 到新对象的映射，以及配对摘要 |
| [manifest.jsonl](manifest.jsonl) | 每页的分集、页 ID、2.0 输入、源稿、原图、3.0 主文件和附件的 SHA-256 |
| [report.json](report.json) | 迁移前的清单摘要、排除页码、计数及索引摘要 |
| [verification.json](verification.json) | 候选导出时的输入修订、程序和日志摘要、回读与原图核验记录 |
| [cutover.json](cutover.json) | 切换前提交、切换后的版本、清单、覆盖记录、Schema 及核验记录摘要 |

候选的基线为数据集 `2937cba`、guji-ocr `bb54daa04`。正式切换前的数据集提交 `a97194a` 与 guji-ocr `d3476ac59` 的对应数据已逐页核对。分集清单仅提升分集版本，旧报告的清单摘要按切换前文件保留。80 个无独立原图的页码没有主文件或附件。

## 从 Git 历史读取 2.0

含有提交 `a97194a` 的仓库可以直接读取旧版文件。以第 195 页为例，下面的命令计算旧文件的 SHA-256，可与索引中同页的 `source_sha256` 核对。

~~~sh
git show a97194a:data/子集/labels/annotations/kwyd-00195.json | shasum -a 256
~~~

日常单页校验使用 `tools/check_collections.py`。转换回归测试优先使用本地附件，也可从切换前的 Git 提交加载同一批旧文件。

## 从本地附件恢复第 195 页

在保存有本地附件的切换工作树根目录运行。先按[磁盘使用规范](../../docs/standards/data-storage.md)在外置卷设置 `TMPDIR`、`TMP` 和 `TEMP`，按[迁移说明](../../docs/specs/annotation-v3-migration.md)准备 Python 环境。

~~~sh
py=var/venvs/annotation-v3/bin/python
work=$(mktemp -d "${TMPDIR:?}/restore.XXXXXXXX")
"$py" -B tools/migrate_v3.py restore \
  data/子集/labels/annotations/kwyd-00195.json \
  migrations/2.0-to-3.0/attachments/子集/kwyd-00195.migration.json.gz \
  "$work/kwyd-00195.json"
git show a97194a:data/子集/labels/annotations/kwyd-00195.json | cmp - "$work/kwyd-00195.json"
~~~

`restore` 校验页 ID、输入和输出摘要、ID 映射，且拒绝覆盖已有文件。`tools/check_migration.py` 可校验全书，配合 `--original-root` 可逐字节对照旧工作树。详见[迁移说明](../../docs/specs/annotation-v3-migration.md)。

**此目录保持冻结。** 后续校改保留新一批的输入与附件，不能覆盖本批归档。当前页有新修订时，应取切换时的主文件配对还原。旧附件不能将后续新增的 3.0 特性反向转换成 2.0。
