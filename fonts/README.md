# 字体目录

fonts/ 保存数据集正式使用或随数据包提供的字体文件。字体不按分集复制。当前迁入七份 TTF，并以 [SHA256SUMS](SHA256SUMS) 登记文件摘要。

字体文件的来源、版本或修订号、码位覆盖和再分发条件必须在发布前核对。当前旧仓库只说明这些字体的许可尚未核验，因此本仓库保留 `rights_status = unverified` 的来源状态，不据此宣称字体可以自由再分发。许可未核验的字体不得单独发布为公开字体包。

新增或替换字体时，核对文件来源、字形和字符覆盖范围，更新 SHA256SUMS，并记录受影响的数据集版本。查看器需要的 CSS 映射和字体子集由 kxzd-dataset-viewer 仓库维护。

```sh
(cd fonts && shasum -a 256 -c SHA256SUMS)
```

v0.0.2 更新了武英殿小字 plane0 字体。选择范围、校验和回滚记录见[数据集版本更新流程规范](../docs/standards/version-update.md)和[版本变更记录](../docs/changelog/v0.0.2.md)。
