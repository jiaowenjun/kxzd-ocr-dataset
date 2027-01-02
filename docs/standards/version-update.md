# 数据集版本更新流程规范

适用于 `kxzd-ocr-dataset` 的转写校订、补标、字体更新和全书发布。发布顺序为 **冻结来源 → 重导和复核 → 按集提交 → 全量验收 → Git 标签 → 两个数据平台 → 登记结果**。各步骤保留输入、输出和校验记录。实例见 [v0.0.2 更新记录](../changelog/v0.0.2.md)。

## 1. 确定范围和版本

| 对象 | 维护位置 | 变更规则 |
| --- | --- | --- |
| 转写稿和候选字形 | `guji-ocr` 的 `.gj`、人工评选记录、SVG 图集 | 从实际保存的文件取值，保留未提交的修订。不要回写评选进度或直接在平台编辑正文。 |
| 正式数据 | 本仓库的 `data/`、`fonts/` | 扫描原图按不可变资料管理。原图纠错另按[目录和 Git 规范](dataset-layout-and-git.md)登记并复核几何。 |
| 分集版本 | 各集 `manifest.json` 的 `collection_version` | 修改该集原图、标注、覆盖或清单就递增一次。小修订例如 `1.0.0 → 1.0.1`。只改共享字体无需提升所有分集版本。 |
| 全书版本 | 根目录 `VERSION` 和同名 Git 标签 | 补丁号用于纠错及字形修订，次版本用于兼容性新增，主版本用于不兼容变更。仅改文档或托管布局可沿用数据版本。 |
| 标注格式和应用 | 单页 `schema_version`、独立查看器仓库 | 只有对应接口或应用发生变化时才调整。数据发布不触发查看器发版或腾讯云部署。 |

从 v0.0.2 开始，正式版本由 GitHub 数据仓库的 **Git 标签** 固定。停止生成和上传 GitHub Releases 数据包，保留 v0.0.1 历史附件。Hugging Face 和 ModelScope 分别同步原始文件、字体及预览元数据。详见[多平台分工](distribution.md)。

## 2. 准备工作卷和基线

在数据仓库根目录使用 Bash。先按[存储规范](data-storage.md)设置外置工作目录 `KXZD_WORK` 和各客户端缓存，设置 `GUJI` 指向上游工作树、`PY` 指向其已安装依赖的 Python。按[校验指南](../guides/release-process.md)准备仓库校验环境。确认 Node 可直接加载 TypeScript，原图归档盘和构建目录均已挂载。空间不足或链接失效时停止相关写入。

```bash
set -euo pipefail
df -h . "$KXZD_WORK/tmp" "$GUJI/var/experiments"
run=$(mktemp -d "$KXZD_WORK/tmp/revision.XXXXXXXX")
export TMPDIR="$run" TMP="$run" TEMP="$run" PYTHONDONTWRITEBYTECODE=1
gold="$GUJI/datasets/kangxi-gold"
validator=var/venvs/annotation-v3/bin/python
"$validator" -B -c "import jsonschema_rs"
git status --short --branch
git -C "$GUJI" status --short
git ls-remote origin refs/heads/main 'refs/tags/v*'
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

记录上版标签、源提交、上游提交及本批使用的工作树文件摘要。确认目标标签尚未使用，并从最新主分支创建工作分支。只暂存本批文件。输入含未提交修订时，提交号本身无法重现工作树，须另存源稿摘要、实际使用的转换程序和冻结选择。备份、原图裁片、试验字体和日志保存在外置工作卷，禁止提交凭据、缓存和大包。

## 3. 从修订稿更新单页 JSON

日常校对同步只处理上次同步后新增或修改的 `.gj`。**不做全书摘要校验。** 选页、导出、暂存、写回和复查使用同一批候选页。正式发布验收另见第 5 节。

1. 以最近一次已同步的 `guji-ocr` 提交为基线，合并后续提交、暂存区、工作区及未跟踪的新增稿。上批带入过未提交稿时，合并上批记录的页码，逐页排除已经同步的内容，并检查可能的回退。结合对应 `edit-history/NNNN.jsonl` 核对最后一次保存。删除、改名和覆盖状态变化单独核实。已知本批页码时直接设置 `candidates` 数组。
2. 对候选页核对分集、原书页码、五位 `page_id` 和原图身份。仅对这些页用 [gj_updates.py](../../tools/gj_updates.py) 比较源稿原始字节的 SHA-256 与 `provenance.source_text_sha256`，保留换行、空白、异体字与私用码。空候选集直接结束，禁止省略 `--pages` 触发默认全书扫描。以下 Bash 示例中的 `GJ_BASE` 取自上次同步记录。

```bash
drafts=datasets/kangxi-gold/annotations
git -C "$GUJI" diff --name-only --diff-filter=AM --no-renames "${GJ_BASE:?请设置上次同步的上游提交}" -- "$drafts" > "$run/paths"
git -C "$GUJI" ls-files --others --exclude-standard -- "$drafts" >> "$run/paths"
# 上批同步时尚未提交的稿页也要复查。PREVIOUS_DRAFT_PAGES 为可选的逐行页码文件。
{
  sed -nE 's|^.*/([0-9]+)\.gj$|\1|p' "$run/paths"
  if [[ -n "${PREVIOUS_DRAFT_PAGES:-}" ]]; then
    cat "$PREVIOUS_DRAFT_PAGES"
  fi
} | awk '/^[0-9]+$/ {print $1 + 0}' | sort -nu > "$run/candidates"
candidates=()
while IFS= read -r page; do
  candidates+=("$page")
done < "$run/candidates"
if (( ${#candidates[@]} )); then
  check=("$validator" -B tools/gj_updates.py --gold "$gold" --pages "${candidates[@]}")
  "${check[@]}" > "$run/pages"
  if test -s "$run/pages"; then
    xargs -n 32 "$PY" "$GUJI/tools/dataset/generate_page_annotations.py" \
      --pretty --output-dir "$run/generated" < "$run/pages"
    "${check[@]}" --generated "$run/generated" --output "$run/review" > "$run/confirmed"
    cmp "$run/pages" "$run/confirmed"
  fi
fi
```

3. `review/data/<集名>/labels/annotations/` 保存 3.0 待复核结果。上游生成的 2.0 中间文件经源稿投影、双版本对照和附件还原后才能进入该目录。`review/attachments/` 保留本批中间文件的附件，随修订记录另存外置卷，切勿覆盖 `migrations/2.0-to-3.0/`。工具复查稿件摘要、页 ID、图片文件名、宽高、SHA-256 和原审核状态，将 `image.path` 统一到分集根相对路径。若人工框线发生变化、导出页集合不符或源稿再次修改，先核查并在新目录重做。
4. 对本批每页差异检查正文、字形、字格、标记、读序、几何、鱼尾栏、人工框线和来源摘要。对纯换字，核实对应 `units[id].text`、位置和关联 ID。用 `read_flow` 比对保留空格和换行的正文，并核对去除空白后的码点区间。若版面数据完全相同，保留原几何来源，只更新转写稿摘要。变动超出预期时返回源稿和原图核查。确认后逐个替换已复核的目标文件，重跑本批 `"${check[@]}"`，确认输出为空。记录本次上游提交、未提交源稿页码和摘要。勘误按查看器 UTF-16 选区、原文与每个标记字格逐一核对。仅部分字格修订时保留待处理状态。
5. 新增或取消正式标注时，单独处理 `labels/coverage.json`。每页必须在正式 JSON 和覆盖记录之间二选一。保留待核页的原因，不能用缺少标注推断纸面空白。完成人工核验后可将覆盖状态更新为 `blank`，但不得把 `pending` 或尚未核实的 `unannotated` 自动转成 `blank`。工具不会把覆盖状态自动转成正式标注。不得擅自把初次转写或机器几何提升为人工终审。

### 卷首、等韻与新增页

单页依照[标注规范](../specs/kangxi-ocr-dataset-format.md)。正式标注按 [3.0 Schema](../specs/kangxi-page-annotation-3.0.schema.json) 及语义约束校验，检查逻辑网格、同格排法、列缝位置和原图几何。以第 195 页为例，正文读序不含列缝中的「開」「口」。两个列缝对象应分别连接右起第 4、5 列及第 10、11 列。

- `gj_updates.py --pages` 只输出已有单页 JSON 且源稿摘要变化的页码。对首次补标和格式迁移，按原始页码明确列出候选页，不能只靠摘要筛选。只有页头或全列均为 `*$` 的空格稿，必须核对本面内容后才可导入[页面内容标注](../specs/kangxi-ocr-dataset-format.md)。不得由空稿直接生成占位文档。无独立原图的页码在清单中保留 `image: null`，跳过 .gj 校对和 JSON 标注。已有页面内容标注的页新增正文时，应单独复核类别和转写范围。
- 在外置暂存目录用上游生成器的 `--pretty --output-dir` 重导候选页。对每份新文档调用 `gj_updates.normalize(doc, page, gj)`，其中 `page` 为对应分集清单的页记录，`gj` 为原稿路径。该函数核对原稿字节、原图身份、列缝计数和 UTF-16 位置，返回分集相对路径的文档。普通同步的 `stage` 只接受已有标注且审核状态未变化的页。
- `normalize` 的返回值是 2.0 中间文档。已有标注通过 `stage` 生成 3.0。首次新增需显式执行源稿比对、转换和复核，不可直接复制中间文件。核对 `layout` 的分区、`replica` 的局部校准和轮廓、`figures` 的图饰画幅以及 `rules` 的原图折线和复刻位置。明确无线的页面须在源稿中保留 `//%rules` 声明。
- 上游的 `--rules-only`、`--design-only` 及无正文空栏导出需要旧格式的已核对底稿。迁移附件只保存在本地。按下例将与当前页配对的附件还原到外置目录，给上游命令单独设置 `KXZD_OCR_DATASET_ROOT="$run/base"`。后续已修订的页用最近一批的附件。配对失败时重新核查，禁止用首次迁移附件覆盖后续修订。

~~~sh
rel=data/子集/labels/annotations/kwyd-00293.json
side=migrations/2.0-to-3.0/attachments/子集/kwyd-00293.migration.json.gz
mkdir -p "$run/base/$(dirname "$rel")"
"$validator" -B tools/migrate_v3.py restore "$rel" "$side" "$run/base/$rel"
KXZD_OCR_DATASET_ROOT="$run/base" "$PY" "$GUJI/tools/dataset/generate_page_annotations.py" \
  --pretty --rules-only --output-dir "$run/generated" 293
~~~

- 人工核验状态单独复核。仅当原图、栏位、轮廓及其引用一致时保留原鱼尾栏核验结论。版心转写的核验状态仍单独处理。新增页保持导出时的机器候选状态。
- 递增 `collection_version`。覆盖范围变化时同步更新 `coverage.json`。检查目标页的 `units`、`gaps` 和 `flows`，分别比对正文及各列缝流。运行 `"$validator" -B tools/check_collections.py --skip-image-hash --pages "${candidates[@]}"` 核对关联，另行复核候选页原图摘要。保留未改页的字节和版本记录。参见[子集 1.1.0 记录](../../data/子集/README.md)。

## 4. 按人工 SVG 评选更新小字

1. 在上游按 `docs/kangxi-svg-font-update-spec.md` 冻结完整选择。以频次表的 `frequencyRank ≤ N` 截止，列出非汉字空档，分别统计沿用、改选、新增、缺选。核对码位、候选号、原图页、裁框、候选包和图集摘要。缺选或摘要不符时停止构建，不用自动评分或后续字补位。
2. 用上版数据字体、上版冻结选择和上游工作字体核对基线。如果上游应用安装进度与数据集不同，按数据集上版统计差异，核实基底、完整映射及非目标轮廓。分别留存合并小字和分平面工作字体基线。将冻结结果保存为 `$run/selections.json`，设置 `FONT_BATCH` 为本次唯一的字形批次名。

```bash
mkdir "$run/base" "$run/versions"
cp -L fonts/kxzd-wyd-small.ttf "$run/base/"
cp -L "$GUJI"/var/experiments/kangxi-small-all/fonts/guji-plane*-kangxi-top31282.ttf "$run/base/"
batch="${FONT_BATCH:?请设置本批字形版本}"
(
  cd "$GUJI"
  "$PY" tools/fonts/build_reviewed_kangxi_svgs.py \
    "$run/selections.json" "$run/versions/$batch" "$run/trial" \
    --work var/experiments/kangxi-small-all
  "$PY" tools/fonts/restore_small_trace_glyph_version.py "$batch" \
    --archive "$run/versions" --base-fonts "$run/base" --output "$run/rebuild"
)
```

3. 核对归档清单各项摘要、原图裁片、遮罩和 SVG，比较试验与独立重建 TTF 的 SHA-256。检查字符映射、字形顺序、非目标轮廓和度量，按上游规范复核跨码位同形、渲染及风险提示。区分已评选字数和实际修改轮廓数。安装前再次比对截止范围内的人工选择。
4. 将验收通过的改动按码位写入 `fonts/kxzd-wyd-small.ttf`，保留其余字形及度量。工作字体按平面分开，不能直接覆盖合并字体。更新 `fonts/README.md`、`fonts/SHA256SUMS`，确认清单覆盖所有正式 TTF。数据仓库的字体更新不改写上游应用的安装登记、系统字体或查看器。保留冻结选择、原始基线、重建记录和复核结论以便下一版比较。

## 5. 提交、合并和固定版本

- 按分集分别提交标注、覆盖及清单，核对分集校验结果，逐集推送并确认远端提交。共享字体与工具、文档分别提交。更新 `VERSION` 和 `docs/changelog/`，写明分集、页码、摘要、来源与权利状态。
- 执行[发布校验](../guides/release-process.md#校验)，再运行 `git diff --check`，核对改动清单与预期一致。清单、页码、文件布局和覆盖状态按全书检查，单页 JSON 只校验本次改动页，字体摘要及工具测试按发布流程核验。原图只有在发生变更时才读取并校验 SHA-256，范围限于变更图片。禁止发布 `restricted` 内容。如实保留 `unverified`。
- 通过 Pull Request 审阅后合并。确认主分支的数据树与通过验收的版本相同、工作树干净、上游输入未变。以下命令应在对应主分支提交执行，禁止覆盖同名标签。

```bash
version=$(cat VERSION)
git tag "$version" HEAD
git push origin "refs/tags/$version"
git ls-remote origin "refs/tags/$version"
```

## 6. 增量同步、验收和恢复

1. 从同一标签按[在线同步命令](../guides/release-process.md#在线原始数据发布)分别生成新暂存目录。确认平台当前提交未变。单页修订通常涉及该页 JSON、该集清单和 `images/metadata.jsonl`。另检查数据卡片、变更的字体及其摘要。意外出现 JPG、删除项或无关分集时先查原因。
2. Hugging Face 使用 `main`，ModelScope 使用 `master`。分别上传各自的差异，优先用一次提交同步关联文件。禁止把增量目录用作全量镜像。分别核对[平台可用性差异](distribution.md#平台可用性差异)，不得直接复制另一平台的导出目录。补传缺失原图时，须将该图纳入差异比较并校验摘要，不能仅依赖 `--skip-image-hash` 的导出结果。
3. 再次比对远端清单、大小和摘要，确认无遗漏和意外文件。逐集核对预览行数，抽查修订页、无标注页、标注路径、文字和字体下载。平台预览可能异步更新，应分别记录文件验收和预览状态。
4. 在版本记录中补登 Git 标签、源提交、各平台提交及验收结果。发布后的登记可单独提交，保持原标签不动。某平台失败时保留已成功的平台提交，从相同来源重新比较并补传。若源数据本身有误，依据前版与备份纠正受影响文件，发布新的修订版本，禁止强推或移动既有标签。
