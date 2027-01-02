# 分集清单与路径规范

本规范定义分集页目、图像引用和标注覆盖关系。一个分集目录就是该分集数据包的输入根目录。

分集版本 `collection_version` 与标注的 `schema_version` 分开维护。分集 2.x 的正式 JSON 采用[单页 3.0](kangxi-ocr-dataset-format.md)，分集 1.x 的历史文件为 2.0。清单自身的版本、页 ID、文件路径、原图和覆盖记录均沿用原约定。迁移附件位于分集之外，不计入正式标注数量。

## 路径布局

~~~text
data/<集名>/
├── README.md
├── manifest.json
├── images/
│   └── <原始文件名>.jpg
└── labels/
    ├── coverage.json
    └── annotations/
        └── kwyd-NNNNN.json
~~~

集名使用固定目录名，例如 子集、補遺。单页 JSON 中的图片路径从该分集根目录解析，例如 images/01_0006_L.jpg。发布包解压后，仅凭包内相对路径即可打开图片和标注。

## 稳定 ID

页面主键是武英殿本原书页码，类型为正整数。可读 ID 为 kwyd- 加五位、左侧补零的原书页码，例如第 312 页为 kwyd-00312。

分集 ID 固定为：子集 zi、丑集 chou、寅集 yin、卯集 mao、辰集 chen、巳集 si、午集 wu、未集 wei、申集 shen、酉集 you、戌集 xu、亥集 hai、補遺 buyi、備考 beikao。

页 ID 不随分集版本、扫描图版本、标注修订或分包顺序改变。页码、ID 和 annotation 文件名必须一一对应。

## 分集总索引

仓库中的 data/catalog.json 只列分集标识和清单路径。清单路径相对于 data/。示例：

~~~json
{
  "schema_version": "kxzd-collection-catalog/1.0",
  "collections": [
    {
      "id": "zi",
      "name": "子集",
      "order": 1,
      "manifest": "子集/manifest.json"
    }
  ]
}
~~~

全仓库校验器逐集读取清单，并检查所有 page_id 全局唯一。

## 分集清单

data/<集名>/manifest.json 是该集页目和图像信息的唯一权威来源。至少包含：

| 字段 | 规则 |
| --- | --- |
| schema_version | 固定格式标识，例如 kxzd-collection-manifest/1.0。 |
| collection_id | data/catalog.json 中的稳定 ASCII ID。 |
| collection_name | 固定中文目录名。 |
| collection_version | 该集可独立发布的数据版本。 |
| source 或 sources | 本集统一来源，或按页面拆分的来源、出处和权利状态，不包含本机绝对路径。 |
| pages | 按整数 page 严格递增，包含本集所有页目的数组。 |

source 至少包含 title、edition、provider、rights_status 和 rights_note。rights_status 只能是 unverified、cleared 或 restricted。cleared 必须在 rights_note 中说明许可依据和条件；restricted 内容不得公开分发。若同一分集包含不同来源或授权条件，使用 sources 数组，条目结构与 source 一致，并在每条有图像的 page 上以 source_id 指向对应来源。扫描图、标注和字体的授权条件不同时分别记录。状态为 unverified 时如实记录，不得写成已获公开再分发许可；公开仓库不等于取得图像、转写或字体的授权。

pages[] 每项至少包含正整数 page、全局稳定的 page_id、image_status 和 image。page_id 必须等于 kwyd- 加 page 左侧补零至五位。image_status 只能是 available 或 not_available。available 时 image 必须是对象，不得有 image_note。not_available 时 image 必须为 null，并提供非空 image_note 解释原因。

| 字段 | 规则 |
| --- | --- |
| image_status | available 或 not_available。 |
| image | available 时含路径、尺寸和 SHA-256；not_available 时为 null。 |
| image_note | 仅 not_available 时必填，写明缺图原因或核验状态。 |

图像存在时，image 对象至少包含 path、width、height 和 sha256。path 是从分集根目录解析的 UTF-8 相对路径，使用正斜线。width、height 为正整数。sha256 是按实际 JPG 字节计算的 64 位小写十六进制摘要。无图时 image 为 null，并用 image_status 和 image_note 说明原因。无独立原图的页码保留目录和覆盖记录，不进入校对或单页标注范围。

示例：

~~~json
{
  "schema_version": "kxzd-collection-manifest/1.0",
  "collection_id": "zi",
  "collection_name": "子集",
  "collection_version": "1.0.0",
  "source": {
    "title": "康熙字典",
    "edition": "武英殿本",
    "provider": "迁移前填写来源机构或来源链接",
    "rights_status": "unverified",
    "rights_note": "迁移前核实扫描图和标注的公开及再分发条件"
  },
  "pages": [
    {
      "page": 312,
      "page_id": "kwyd-00312",
      "image_status": "available",
      "image": {
        "path": "images/01_0006_L.jpg",
        "width": 1891,
        "height": 3284,
        "sha256": "以实际文件摘要替换的64位小写十六进制值"
      }
    }
  ]
}
~~~

此示例仅说明字段和路径，不能作为真实数据记录提交。所有页目都保留在 pages 中。不得因扫描缺失、暂未标注或待确认而删掉页码。

## 单页 JSON 关系

正式标注路径为 labels/annotations/<page_id>.json。单页 JSON 至少满足：

1. page_id 与文件名一致。
2. source.source_page 等于清单中的整数 page。
3. 有原图时，image.path、宽、高及 SHA-256 与同一 page_id 的清单图像字段完全一致。
4. 图像对象从分集根目录解析，不解释为仓库根目录相对路径或查看器服务器路径。
5. 原始扫描集无独立原图的页码不生成单页 JSON，不复用站点图或相邻扫描图。
6. 已核查无正文的页面以[页面内容标注](kangxi-ocr-dataset-format.md)保存类别和观察依据。只有页头或空字符串不能替代核查结果。

图像内容变更时更新清单摘要，并复核所有依赖图像坐标的字段。不得只更新清单摘要来掩盖重新压缩、裁切或像素修改。

## 覆盖文件

当前 7,658 个有图页均有 JSON，各分集 `labels/coverage.json` 只登记无独立原图的 80 个页码，使用 `unannotated`，在 `reason` 说明排除原因。覆盖文件只说明没有对应单页 JSON 的页目状态和原因，不复制已标注页内容。格式如下：

~~~json
{
  "schema_version": "kxzd-label-coverage/1.0",
  "pages": [
    {
      "page": 9,
      "status": "pending",
      "reason": "正文存在，版面标签尚待复核"
    },
    {
      "page": 42,
      "status": "unannotated",
      "reason": "当前仅有页码转写，原纸面是否空白未核实"
    }
  ]
}
~~~

status 只能是 pending、unannotated 或 blank。pending 表示已有待处理内容或待复核问题；unannotated 表示当前没有正式单页 JSON，且原纸面是否空白尚未确认；blank 表示没有正式单页 JSON，且纸面已经人工确认为空白。reason 必须说明当前证据和缺少的工作。页码只能出现一次，且必须在同一分集 manifest.json 中。

清单中的每个页必须满足以下之一：

- 有且仅有一份正式单页 JSON；
- 在 coverage 中有且仅有一条未标注状态及其原因。

初次迁移需把旧 labels/coverage.json 的空白页、待处理页和历史卷首页记录逐项核对到新分集。旧记录中的“空白”不代表纸面已逐页确认空白，应映射为 unannotated 并保留核验限制。完成逐页人工核验后，才可将对应记录更新为 blank，并在 reason 中保留确认依据。若卷首页已存在正式 JSON，使用该 JSON，不把同页再次记为缺标状态。

## 分集打包

每个分集包以 data/<集名>/ 为输入，包根目录包含 README.md、manifest.json、images/、labels/coverage.json、labels/annotations/ 和生成的 SHA256SUMS。

SHA256SUMS 由打包工具生成，不作为临时输入复制回仓库。解压后所有 manifest 和单页 JSON 路径必须直接可用。不同分集不得混入同一个分集包。
