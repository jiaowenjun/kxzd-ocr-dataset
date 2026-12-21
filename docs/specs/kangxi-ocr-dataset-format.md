# 康熙字典 OCR 标注格式

当前单页格式沿用 kangxi-page-annotation/2.0。数据版本、标注格式版本和查看器版本分别维护。分集的 manifest.json 管理页码和原图身份，labels/annotations/ 下的单页 JSON 管理该页的转写、字形、读序、几何和核验状态。

## 路径

单页 JSON 以所属分集为根解析图片：

```text
data/<集名>/
├── manifest.json
├── images/<原始文件名>.jpg
└── labels/annotations/kwyd-NNNNN.json
```

单页 JSON 的 image.path 不含 data/<集名>/ 前缀，示例为 images/01_0006_L.jpg。它必须与同一分集 manifest.json 中的 pages[].image.path 一致。查看器、发布服务器和分桶目录不能写入数据路径。

## 迁移约束

旧仓库的根 manifest.json 和 labels/annotations/ 已按分集迁移。迁移保留页 ID、原始文件名、图像字节和 SHA-256，只将图片路径改为分集根目录相对路径。旧版站点分桶路径、本机绝对路径和临时生成路径不得进入新标注。

## 标注关系

page_id 必须与文件名及 source.source_page 对应。图像存在时，单页 JSON 的 image.path、width、height 和 sha256 必须与清单逐字一致。正式标注的覆盖状态由分集 labels/coverage.json 管理，未标注页不生成占位 JSON。

几何对象使用原图像素坐标，原点在左上角。标注字段和核验状态保持旧格式 2.0 的定义，新增字段要保持自包含、单一事实来源和应用部署解耦。
