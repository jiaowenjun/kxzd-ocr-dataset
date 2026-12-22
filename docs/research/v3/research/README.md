# v3 统计与复核

本目录的统计针对仓库当前 v0.0.2 数据，不引用 v2 的 6,772 页旧快照。

```sh
python count.py ../../.. /path/to/unicode-18.0.0 research-output
python outlines.py ../../.. research-output
```

`count.py` 遍历 13 个分集的 manifest、coverage 和单页 JSON，核对图片摘要、字符范围、字格关联、读序、圈和书名框，再写出以下文件。

- `summary.json` 保存总量、页覆盖、标注状态、Unicode 统计、字体摘要和私用码位统计。
- `collections.csv` 保存各分集页目、扫描图和标注数量。
- `pages.csv` 保存逐页对象数量。
- `coverage.csv` 保存 Unicode 平面和区块的分母、正文码位数和覆盖率。
- `private.csv` 保存项目私用字符出现的页、序号、列和原图字框。

`outlines.py` 比较 `guji-plane*.ttf` 与 `guji-wuyingdian-plane*.ttf` 的轮廓坐标，说明字体复刻中哪些映射改变。轮廓差异不用于推断字符身份。

本版使用 Unicode Character Database 18.0.0 的最终 `PropList.txt` 和 `Blocks.txt`。用户给出的 CText 页面在核查日返回 HTTP 403，版本学例子改用可访问的《康熙字典》网上版“乑”和“事”条目。
