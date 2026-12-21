# 分集校验与发布

分集发布只包含数据资产。查看器和桌面应用在 kxzd-dataset-viewer 仓库构建与发布。

## 校验

在外置工作卷准备临时目录后，在仓库根目录运行：

```sh
python3 tools/check_collections.py
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

校验失败时不打包。--skip-image-hash 只适用于修改文档后的快速结构检查，正式发布必须运行默认的全量图片摘要校验。

## 打包

使用外置工作卷输出目录。打包工具会重新执行分集结构检查，并生成 ZIP 和 SHA256SUMS，不把 ZIP 写回仓库：

```sh
export KXZD_WORK=/Volumes/GujiOCR-Work/kxzd-ocr-dataset
task_tmp=$(mktemp -d "$KXZD_WORK/tmp/release.XXXXXXXX")
export TMPDIR="$task_tmp" TMP="$task_tmp" TEMP="$task_tmp"
python3 tools/pack_collection.py \
  --collection zi \
  --output "$KXZD_WORK/var/releases/子集-v1.0.0"
```

发布说明记录分集版本、源提交、页码范围、原图和标注数量、清单 SHA-256、ZIP SHA-256、覆盖状态和权利状态。GitHub Releases、Hugging Face、Txy 等托管位置应使用同一 ZIP 和摘要。查看器仓库通过数据版本、提交和清单摘要固定它使用的数据快照。

## 权利

构建成功和 SHA-256 校验通过不能代替来源和再分发权利核验。发布说明必须逐项如实列出扫描图、标注和字体的 rights_status。当前状态为 unverified 时，发布说明要明确指出尚未核验，不得宣称内容可自由再分发。restricted 内容不得放入公开发布附件。

字体包单独生成：

~~~sh
python3 tools/pack_fonts.py \
  --output "$KXZD_WORK/var/releases/kxzd-ocr-dataset-fonts-v0.0.1"
~~~
