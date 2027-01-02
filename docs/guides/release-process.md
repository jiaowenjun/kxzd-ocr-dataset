# 数据校验与在线同步

正式版本按[数据集版本更新流程规范](../standards/version-update.md)固定 Git 标签，再按[多平台分工](../standards/distribution.md)同步原始文件。从 v0.0.2 起不再生成或上传 GitHub Releases 附件。

## 校验

先按[磁盘规范](../standards/data-storage.md)在外置工作卷准备临时目录和缓存。在仓库根目录运行。Python 3.10 及以上版本需安装[固定版本的 Schema 校验器](../../tools/requirements-v3.txt)。涉及平台客户端的环境也需安装同一依赖。

```sh
df -h . var tmp "$TMPDIR"
python3 -m venv var/venvs/annotation-v3
. var/venvs/annotation-v3/bin/activate
python3 -m pip install -r tools/requirements-v3.txt
# 指定对应源稿仓库，启用真实页面的转换与暂存测试
export KXZD_GUJI_ROOT="${GUJI:?请设置 guji-ocr 仓库绝对路径}"
python3 -B -m unittest discover -s tools
python3 -B tools/check_collections.py
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

校验失败时停止发布。清单、页码、覆盖关系、文件路径和文件集合按全书校验。单页 JSON 只解析和校验本次改动页，使用 `--pages` 明确指定页码。原图未变更时使用 `--skip-image-hash`，不读取图片字节。变更页 JSON 仍会交叉核对页面身份和图片字段。在线增量比较也可添加 `--skip-image-hash`，避免读取未变更原图字节。

```sh
python3 tools/check_collections.py --skip-image-hash --pages 348 349 1136 1355 3809 6385
```

回归测试从本地附件或切换前的 Git 提交 `a97194a` 读取 2.0 样本。缺少两者时将跳过这些测试。迁移附件仅在本地保留，使用附件核验首次切换时，在切换快照额外运行 `python3 -B tools/check_migration.py`，按[归档说明](../../migrations/2.0-to-3.0/README.md)复核主文件和迁移附件。如须检查全部查询视图，给测试命令设置 `KXZD_AUDIT_ALL=1`。后续单页校改不会更新首次迁移的摘要。

## 在线原始数据发布

先按[存储规范](../standards/data-storage.md)设置工作卷、临时目录和缓存。从指定版本的干净工作树运行以下命令。使用已登录的 Hugging Face 和 ModelScope 客户端，令牌留在各自客户端的凭据管理中。比较两个平台分别需要 Python 包 `huggingface_hub` 和 `modelscope_hub`，可以在各自的环境执行。

~~~sh
df -h "$KXZD_WORK" "$TMPDIR"
export HF_HUB_CACHE="$KXZD_WORK/var/hf-hub" HF_XET_CACHE="$KXZD_WORK/var/hf-xet"
export HF_DATASETS_CACHE="$KXZD_WORK/var/hf-datasets"
export MODELSCOPE_CACHE="$KXZD_WORK/var/modelscope"
stage=$(mktemp -d "$TMPDIR/hubs.XXXXXXXX")
python3 tools/hub_dataset.py --compare hf --skip-image-hash --output "$stage/hf"
python3 tools/hub_dataset.py --compare ms --skip-image-hash --output "$stage/ms"
~~~

每条命令先校验全书清单、文件布局、权利状态、字体摘要和本次改动页，再生成卡片及分集索引，并比较远端文件大小和摘要。预览索引会读取各页转写内容，不把这一步当作单页 JSON 结构校验。输出目录只包含新增或发生变化的文件。仅远端存在的文件单独列在标准错误中，平台管理的 `.gitattributes` 除外。请使用新的输出目录，检查输出清单，只有确有变更时才上传。两个平台的卡片均从根目录 VERSION 读取全书版本并链接到相应的 Git 标签。

全量导出时把 `--compare hf` 或 `--compare ms` 分别替换为 `--platform hf` 或 `--platform ms`，并预留足够的外置空间。不同平台可能存在[可用性差异](../standards/distribution.md#平台可用性差异)，不可将一个平台的导出目录直接上传到另一个平台。

~~~sh
hf upload jiaowenjun/kxzd-ocr "$stage/hf" . --repo-type dataset
modelscope upload jiaowenjun/kxzd-ocr "$stage/ms" --repo-type dataset --revision master
~~~

日常修订使用上述增量方式。字体更新时一并维护 `fonts/README.md` 和 `fonts/SHA256SUMS`。三分面小字仅用作外置重建来源。导出工具先按清单核对 TTF 摘要，再将字体原件、说明和清单纳入两平台的差异比较。未登记的字体和 ZIP 不会上传。

首次上传或大批量修订时按分集分批执行，先传原图和标注，后传元数据、总目录和根目录卡片。恢复中断任务时重新导出差异。工具只添加或更新文件，不删除远端多余内容。不要对增量目录使用 `--sync` 或 `--delete`。

验收时在新的暂存目录再次运行两条比较命令，原图未变更时仍添加 `--skip-image-hash`。输出目录应为空，并逐条确认仅远端存在的文件。核对平台许可字段与来源记录。按分集核对预览行数与原图数，分别抽查有标注和无标注的页面，并核对元数据指向的 JSON。以下示例使用 `datasets`、`Pillow` 和支持 `MsDataset` 的 `modelscope`，展示如何取出同一分集的首行。首次加载可能下载对应分集，请将数据缓存也设在工作卷。

~~~python
from datasets import load_dataset
from modelscope.msdatasets import MsDataset

hf_rows = load_dataset("jiaowenjun/kxzd-ocr", "buyi", split="train", streaming=True)
ms_rows = MsDataset.load("jiaowenjun/kxzd-ocr", subset_name="buyi", split="train")
for rows in (hf_rows, ms_rows):
    row = next(iter(rows))
    print(row["page_id"], row["image"], row["transcription_status"])
~~~

## 权利

构建成功和 SHA-256 校验通过不能代替来源和再分发权利核验。版本记录必须逐项如实列出扫描图、标注和字体的 rights_status。当前状态为 unverified 时，版本记录要明确指出尚未核验，不得宣称内容可自由再分发。restricted 内容不得上传至公开仓库或数据平台。
