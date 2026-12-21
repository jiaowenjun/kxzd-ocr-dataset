# 分集校验与发布

按[数据集托管与多平台分工规范](../standards/distribution.md)区分在线原始文件和离线分集包。分集发布只包含数据资产。查看器和桌面应用在 kxzd-dataset-viewer 仓库构建与发布。

## 校验

在外置工作卷准备临时目录后，在仓库根目录运行：

```sh
python3 tools/check_collections.py
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

校验失败时不打包。--skip-image-hash 只适用于修改文档后的快速结构检查，正式发布必须运行默认的全量图片摘要校验。

## GitHub Releases 打包

使用外置工作卷输出目录。打包工具会重新执行分集结构检查，并生成 ZIP 和 SHA256SUMS，不把 ZIP 写回仓库：

```sh
export KXZD_WORK=/Volumes/GujiOCR-Work/kxzd-ocr-dataset
task_tmp=$(mktemp -d "$KXZD_WORK/tmp/release.XXXXXXXX")
export TMPDIR="$task_tmp" TMP="$task_tmp" TEMP="$task_tmp"
python3 tools/pack_collection.py \
  --collection zi \
  --output "$KXZD_WORK/var/releases/子集-v1.0.0"
```

发布说明记录分集版本、源提交、页码范围、原图和标注数量、清单 SHA-256、ZIP SHA-256、覆盖状态和权利状态。ZIP 与配套的 SHA-256 文件上传到 GitHub Releases。Hugging Face、ModelScope 和腾讯云使用同一来源提交的原始文件。查看器仓库通过数据版本、提交和清单摘要固定它使用的数据快照。

字体包单独生成：

~~~sh
python3 tools/pack_fonts.py \
  --output "$KXZD_WORK/var/releases/kxzd-ocr-dataset-fonts-v0.0.1"
~~~

## 在线原始数据发布

先按[存储规范](../standards/data-storage.md)设置工作卷、临时目录和缓存。从指定版本的干净工作树运行以下命令。使用已登录的 Hugging Face 和 ModelScope 客户端，令牌留在各自客户端的凭据管理中。比较两个平台分别需要 Python 包 `huggingface_hub` 和 `modelscope_hub`，可以在各自的环境执行。

~~~sh
df -h "$KXZD_WORK" "$TMPDIR"
export HF_HUB_CACHE="$KXZD_WORK/var/hf-hub" HF_XET_CACHE="$KXZD_WORK/var/hf-xet"
export HF_DATASETS_CACHE="$KXZD_WORK/var/hf-datasets"
export MODELSCOPE_CACHE="$KXZD_WORK/var/modelscope"
stage=$(mktemp -d "$TMPDIR/hubs.XXXXXXXX")
python3 tools/hub_dataset.py --compare hf --output "$stage/hf"
python3 tools/hub_dataset.py --compare ms --output "$stage/ms"
~~~

每条命令先校验数据并生成卡片和分集索引，再比较远端文件大小和摘要。输出目录只包含新增或发生变化的文件。仅远端存在的文件单独列在标准错误中，平台管理的 `.gitattributes` 除外。请使用新的输出目录，检查输出清单，只有确有变更时才上传。

全量导出时把 `--compare hf` 或 `--compare ms` 分别替换为 `--platform hf` 或 `--platform ms`，并预留足够的外置空间。不同平台可能存在[可用性差异](../standards/distribution.md#平台可用性差异)，不可将一个平台的导出目录直接上传到另一个平台。

~~~sh
hf upload jiaowenjun/kxzd-ocr "$stage/hf" . --repo-type dataset
modelscope upload jiaowenjun/kxzd-ocr "$stage/ms" --repo-type dataset --revision master
~~~

日常修订使用上述增量方式。字体更新时一并维护 `fonts/README.md` 和 `fonts/SHA256SUMS`。导出工具先按清单核对 TTF 摘要，再将字体原件、说明和清单纳入两平台的差异比较。未登记的字体和 ZIP 不会上传。

首次上传或大批量修订时按分集分批执行，先传原图和标注，后传元数据、总目录和根目录卡片。恢复中断任务时重新导出差异。工具只添加或更新文件，不删除远端多余内容。不要对增量目录使用 `--sync` 或 `--delete`。

验收时在新的暂存目录再次运行两条比较命令。输出目录应为空，并逐条确认仅远端存在的文件。核对平台许可字段与来源记录。按分集核对预览行数与原图数，分别抽查有标注和无标注的页面，并核对元数据指向的 JSON。以下示例使用 `datasets`、`Pillow` 和支持 `MsDataset` 的 `modelscope`，展示如何取出同一分集的首行。首次加载可能下载对应分集，请将数据缓存也设在工作卷。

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

构建成功和 SHA-256 校验通过不能代替来源和再分发权利核验。发布说明必须逐项如实列出扫描图、标注和字体的 rights_status。当前状态为 unverified 时，发布说明要明确指出尚未核验，不得宣称内容可自由再分发。restricted 内容不得放入公开发布附件。
