# 字体目录

`fonts/` 保存数据集与 `guji-ocr` 共用的七份正式 TTF。`guji-ocr` 的 `make link-workdirs` 会建立指向此目录的链接。字体文件和摘要在此处维护。 [SHA256SUMS](SHA256SUMS)

字体文件的来源、版本或修订号、码位覆盖和再分发条件必须在发布前核对。当前旧仓库只说明这些字体的许可尚未核验，因此本仓库保留 `rights_status = unverified` 的来源状态，不据此宣称字体可以自由再分发。许可未核验的字体不得单独发布为公开字体包。

新增或替换字体时，核对文件来源、字形和字符覆盖范围，更新 SHA256SUMS，并记录受影响的数据集版本。查看器需要的 CSS 映射和字体子集由 kxzd-dataset-viewer 仓库维护。

```sh
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

v0.0.2 更新了武英殿小字 plane0 字体。选择范围、校验和回滚记录见[数据集版本更新流程规范](../docs/standards/version-update.md)和[版本变更记录](../docs/changelog/v0.0.2.md)。

2026-12-24 更新武英殿小字 Plane 0，去除第 6385 页 U+4F17「众」的底部框线。SHA-256 前缀由 `7f4173fbe5e1` 更新为 `fa67f52c4275`。字形来源和验证记录见 `guji-ocr` 提交 `0a6ebdb1`。

2026-12-25 在上述修复版上增量替换武英殿小字 Plane 0 的 10 个字形。字频评选第 1213–1221 名为「豈仰役炎艸芮退包區」，临时评选为「優」（第 476 页第 5 候选）。SHA-256 前缀由 `fa67f52c4275` 更新为 `44bbbd2afa7e`，字符映射和字序不变。详见 `guji-ocr/docs/research/2026-12-25-kangxi-small-v11.md`。

2026-12-25 宋体、武英殿刻体小字 Plane 0 各新增 U+E7B3，保存第 348 页乑条「音義俱同」前的撇皿、三亻刻形。宋体摘要前缀由 `9562f197396e` 变为 `fa1a6d7717a8`，武英殿刻体由 `44bbbd2afa7e` 变为 `90be64c55a63`。配方和核验见 guji-ocr 的 `docs/research/2026-12-25-U+E7B3第348页小字补录.md`。
