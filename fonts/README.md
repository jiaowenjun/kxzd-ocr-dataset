# 字体目录

自 v0.0.7 起，数据集与 `guji-ocr` 共用两份武英殿刻体。校对应用运行 `make link-workdirs` 后通过符号链接读取。正式文件由本目录维护，摘要见 [SHA256SUMS](SHA256SUMS)。

| 文件 | 码位数 | 用途 |
| --- | ---: | --- |
| `kxzd-wyd-large.ttf` | 49,457 | 大字，沿用原 `guji-large.ttf` 字形 |
| `kxzd-wyd-small.ttf` | 56,824 | 正文小字、版心、勘误和生僻字，合并原三个平面的全书用字 |

自 v0.0.8 起，小字仅发布 `kxzd-wyd-small.ttf`。原先分别加载三个平面的程序应改用这一份文件。Hugging Face 和 ModelScope 的旧大字下载地址 `fonts/guji-large.ttf` 与 v0.0.8 大字内容相同。

小字宋体三份（`guji-plane0.ttf`、`guji-plane2.ttf`、`guji-planef.ttf`）自 2026-12-28 起移入 `guji-ocr` 仓库的 `apps/guji-preview-grid/public/fonts/`，作为常规文件随该仓库 Git 保存，不再存放于本目录；下文涉及宋体的历史记录保留原样。

字体文件的来源、版本或修订号、码位覆盖和再分发条件必须在发布前核对。当前旧仓库只说明这些字体的许可尚未核验，因此本仓库保留 `rights_status = unverified` 的来源状态，不据此宣称字体可以自由再分发。许可未核验的字体不得单独发布为公开字体包。

新增或替换字体时，核对文件来源、字形和字符覆盖范围，更新 SHA256SUMS，并记录受影响的数据集版本。查看器需要的 CSS 映射和字体子集由 kxzd-dataset-viewer 仓库维护。

```sh
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

## 从三份小字重建

已发布的 v0.0.6 仍使用旧文件名。合并源取自数据仓库提交 `72b5ec4ed7db2acf1b4d3cd61f2570246fcb6eb3`。原小字覆盖 134,470 个码位，超过单个标准 TrueType 字体能容纳的字形数。合并时完整保留 Plane 0 的字形、竖排替换和度量，重叠码位按原来的 0、2、F 顺序取字。其余平面保留全部标注的转写、字格、版心及大字库中能匹配的小字，另收录 [校对稿补充字表](../tools/small-font-extras.txt) 的 122 个字。该字表取自合并时 `guji-ocr/datasets/kangxi-gold/annotations/*.gj` 中超出上述范围且原小字有映射的码位。

6,824 页标注中的 31,236 种非大字字格用字均有小字映射。只在大字出现且旧小字没有的 U+FA9B、U+FACE、U+FAD3 仍由大字提供。合并文件含 56,919 个字形，逐码位核验原轮廓、水平度量和原有竖排度量。补充平面原无竖排度量，按基础平面的字高 1024、竖排原点 870 补齐。

按[存储规范](../docs/standards/data-storage.md)设置外置临时目录。在仓库根目录使用 Python 和 fontTools 4.69.1 重建。含「⺝」修订的三份源字体归档在外置工作卷的 `var/font-sources/v0.0.7/`。若该归档不存在，可以从历史标签 v0.0.7 提取到外置目录。

```sh
src=var/font-sources/v0.0.7
# 仅在缺少外置归档时执行下面两行
# mkdir -p var/font-sources && mkdir "$src"
# git archive v0.0.7 fonts/legacy | tar -x -C "$src" --strip-components=2
(cd "$src" && shasum -a 256 -c SHA256SUMS)
python3 tools/merge_small_font.py "$src" "${TMPDIR:?}/kxzd-wyd-small.ttf"
git show v0.0.8:fonts/kxzd-wyd-small.ttf | cmp "$TMPDIR/kxzd-wyd-small.ttf" -
```

这套流程可复现 v0.0.8 的小字文件。后续补字时，可用 `--extra-text` 加入原字库已有的其他字。单独修订的字形应保留并核对，再更新摘要和应用缓存版本。

## 合并后的小字修订

2026-12-31 依据未集第 4661 页「石經攺作⺝」的小字裁片重描 U+2E9D。按「中二畫連左右」接通两道内横，并补齐顶横右端。小字摘要前缀由 `2097ad733520` 更新为 `ce4a93415886`，其余字形、进距和映射不变。未集仍为 1.0.2，已发布的 v0.0.6 不变。

v0.0.7 的三分面版依照合并前提交 `72b5ec4` 恢复，沿用原码位分工。`guji-wuyingdian-plane0.ttf` 的 U+2E9D 使用同一份 SVG 与定位，摘要前缀由 `ee133cc8ec15` 更新为 `d6e9d2533741`。`guji-wuyingdian-plane2.ttf` 与 `guji-wuyingdian-planef.ttf` 均无此码位，文件字节不变。外置的 `var/font-sources/72b5ec4/` 保留合并前原件。

复现本次修订时，以提交 `67fe01d` 的小字字体为基线，使用 `guji-ocr/tools/fonts/sources/2e9d-4661/` 的 SVG 和变换。详见 `guji-ocr/docs/research/2026-12-31-U+2E9D第4661页小字重描.md`。

## 历史记录

未发布修订为大字和小字添加 OpenType `meta` 表的 `dlng = zh-Hant` 设计语言声明。大字摘要前缀由 `6a679fbd2375` 更新为 `d714e0442dfe`，小字由 `ce4a93415886` 更新为 `fc2604cf036e`。字形、度量和字符映射不变。

未发布修订修复 `kxzd-wyd-large.ttf` 的 macOS 字体册警告，删除 Macintosh 平台的空示例文本记录（name ID 19）。摘要前缀由 `62fb67a50308` 更新为 `6a679fbd2375`。字形、度量和字符映射不变，已发布版本未改动。

v0.0.2 更新了武英殿小字 plane0 字体。选择范围、校验和回滚记录见[数据集版本更新流程规范](../docs/standards/version-update.md)和[版本变更记录](../docs/changelog/v0.0.2.md)。

2026-12-24 更新武英殿小字 Plane 0，去除第 6385 页 U+4F17「众」的底部框线。SHA-256 前缀由 `7f4173fbe5e1` 更新为 `fa67f52c4275`。字形来源和验证记录见 `guji-ocr` 提交 `0a6ebdb1`。

2026-12-25 在上述修复版上增量替换武英殿小字 Plane 0 的 10 个字形。字频评选第 1213–1221 名为「豈仰役炎艸芮退包區」，临时评选为「優」（第 476 页第 5 候选）。SHA-256 前缀由 `fa67f52c4275` 更新为 `44bbbd2afa7e`，字符映射和字序不变。详见 `guji-ocr/docs/research/2026-12-25-kangxi-small-v11.md`。

2026-12-25 宋体、武英殿刻体小字 Plane 0 各新增 U+E7B3，保存第 348 页乑条「音義俱同」前的撇皿、三亻刻形。宋体摘要前缀由 `9562f197396e` 变为 `fa1a6d7717a8`，武英殿刻体由 `44bbbd2afa7e` 变为 `90be64c55a63`。配方和核验见 guji-ocr 的 `docs/research/2026-12-25-U+E7B3第348页小字补录.md`。

2026-12-25 为戌集 1.0.3 第 6385 页𨴖条「按」后的小字补入项目私用码位 U+E7B4。宋体 Plane 0 摘要前缀从 `fa1a6d7717a8` 变为 `35f34da68917`，武英殿刻体 Plane 0 从 `90be64c55a63` 变为 `12badf6efd46`。「㐺」与「众」的原有映射、轮廓不变。详见 guji-ocr 的 `docs/research/2026-12-25-U+E7B4第6385页小字补录.md`。

2026-12-26 按临时评选原编号区分两种小字。左上从吉的项目私用字 U+E7B5 补入 Plane 0，武英殿刻体直接描摹第 1136 页候选 1（`12badf6efd46` → `024988c62677`），宋体按「⿰⿱土𠱄巨」构形（`35f34da68917` → `841484d3b7c9`）。左上从去的「𥂇」保留 U+25087，武英殿刻体 Plane 2 用第 3809 页候选 3 重录（`c24a7dd2747e` → `85022f5f7bc1`）。详见 guji-ocr 的 `docs/research/2026-12-26-U+E7B5吉𠱄巨小字补录.md`。

2026-12-29 按人工审核结果，将小字 U+E815 归到扩展 B 的 𠂆（U+20086）。武英殿刻体 Plane 0 撤下旧映射（`024988c62677` → `be36583cb302`），Plane 2 的 U+20086 改用旧位的武英殿轮廓和水平度量（`85022f5f7bc1` → `ae83a471d5b7`）。第 342、650、816、3285 页共六处改用标准码位。第 1062、5142 页仅校注变动，标注同步来源摘要。详见 guji-ocr 的 `docs/research/2026-12-29-U+E815归并U+20086.md`。

2026-12-29 按子集第 519 页原图补回武英殿小字 U+E713 竖心旁的左点。Plane 0 摘要前缀由 `be36583cb302` 变为 `ff786fb461c2`。原有轮廓、进距和码位均保留，标注不变。详见 guji-ocr 的 `docs/research/2026-12-29-U+E713竖心旁左点修复.md`。

2026-12-29 武英殿小字 U+E816 改用子集第 766 页「偏旁作」后的原刻。Plane 0 摘要前缀由 `ff786fb461c2` 变为 `ae1f70a272b3`，字序、映射和其他字形不变。寅集 1.0.4 仅将第 1692 页廾条的该字改为「屮」U+5C6E，第 766、2406 页仍用 U+E816。详见 guji-ocr 的 `docs/research/2026-12-29-U+E816第766页小字重描.md`。

2026-12-29 按寅集第 1692 页廾条「手也从屮从又今」的原刻重描武英殿小字「屮」U+5C6E，保留中竖向左弯出的长撇。Plane 0 摘要前缀由 `ae1f70a272b3` 变为 `ee133cc8ec15`。映射、进距和其他字形不变，U+E816 仍取自第 766 页。寅集维持 1.0.4，标注未改。详见 guji-ocr 的 `docs/research/2026-12-29-U+5C6E屮第1692页小字重描.md`。

2026-12-29 按亥集第 7354 页原图重描武英殿小字 U+F78E0，去除误入的左下版框线，并按宋体同码位中心与标准小字比例重新定位。Plane F 摘要前缀由 `30984a9e4ad1` 变为 `eb3709ea405c`。映射、字序、进距和其他字形不变，标注未改。详见 guji-ocr 的 `docs/research/2026-12-29-U+F78E0第7354页小字重描.md`。

2026-12-29 按寅集第 1376 页原图重描武英殿小字 U+FC50E，去除左上斜框线，并按宋体同码位中心重新定位。Plane F 摘要前缀由 `eb3709ea405c` 变为 `d7b9975ce152`。映射、字序、进距和其他字形不变，标注未改。详见 guji-ocr 的 `docs/research/2026-12-29-U+FC50E第1376页小字重描.md`。
