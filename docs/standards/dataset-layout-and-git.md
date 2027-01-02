# 数据集目录与 Git 跟踪规范

本规范适用于公开仓库 jiaowenjun/kxzd-ocr-dataset。目录名、稳定 ID、页 ID、标注路径和 Git 跟踪方式都是数据接口的一部分。改变约定时，先更新格式文档和读取工具，再迁移数据。

## 责任边界

五个平台的文件范围、版本和同步流程见[数据集托管与多平台分工规范](distribution.md)。

本仓库维护原扫描 JPG、页面 JSON 标注、页目清单、字体来源记录、数据格式、完整性校验和分集数据包。

Web 查看器、桌面应用、UI 资源、应用安装包、应用发布工作流和部署配置由 [kxzd-dataset-viewer](https://github.com/jiaowenjun/kxzd-dataset-viewer) 维护。两个仓库通过数据版本、清单摘要和固定来源提交协作。查看器不得成为扫描图或正式标注的编辑来源。从 v0.0.2 起，数据仓库使用 Git 标签发布版本，停止发布 GitHub Releases。应用安装包仍由查看器仓库发布。

## 仓库目录

~~~text
kxzd-ocr-dataset/
├── VERSION                # 全书版本，与正式 Git 标签一致
├── data/
│   ├── README.md
│   ├── catalog.json
│   ├── 子集/
│   │   ├── README.md
│   │   ├── manifest.json
│   │   ├── images/
│   │   └── labels/
│   │       ├── coverage.json
│   │       └── annotations/
│   ├── 丑集/ ... 亥集/
│   ├── 補遺/
│   └── 備考/
├── migrations/2.0-to-3.0/ # 迁移索引、报告和说明，附件仅保留在本地
├── fonts/
│   └── README.md
├── docs/
│   ├── standards/
│   ├── specs/
│   ├── guides/
│   └── changelog/
├── tools/                 # 数据校验、导入和打包工具
├── .gitattributes
├── .gitignore
└── README.md
~~~

实际分集目录名使用 data/README.md 中列出的准确汉字。示意中的“丑集/ ... 亥集/”仅表示省略，不是目录名。

## 分集目录规则

1. 一个分集目录只包含归属于该集的页目、原图和单页标注。
2. 每集直接包含 README.md、manifest.json、images/、labels/coverage.json 和 labels/annotations/。每集可独立校验和打包。
3. 原图 JPG 平铺在该集 images/ 下，保留来源文件名和原始字节。迁入前确认同一分集内文件名唯一。若遇重名，先用带来源信息的稳定名称消歧，并在迁移记录中保留旧路径和摘要。
4. 单页标注使用 labels/annotations/kwyd-NNNNN.json。NNNNN 是原书页码左侧补零至五位的十进制数字。
5. 同一原书页在一个且仅一个分集中出现。分集页码可以不连续，不通过移动后续页来填补缺页。
6. 路径使用 UTF-8、正斜线 / 和分集根目录相对路径。路径区分大小写，不含绝对路径、盘符、个人目录或指向开发机的符号链接。
7. 只新增真实存在且来源已确认的内容。没有数据的備考可以暂不建立空清单，不用空目录或 .gitkeep 表示已存在的数据。

## 清单与标注

data/catalog.json 是轻量分集目录，只登记稳定分集 ID、显示名、顺序和分集清单路径。它不复制页码、图像摘要或覆盖状态。

每集 manifest.json 列出该集范围内的全部原书页，包括当前没有扫描图或正式标注的页。每条页目至少包含正整数 page、全局稳定的 page_id，以及图像状态。图像存在时记录分集根目录相对路径、宽高和原始文件 SHA-256；没有图像时以明确的空值和原因表示，不能省略该页。

页面主键沿用 kwyd-NNNNN。标注中的 page_id 与 source.source_page 必须对应。单页 JSON 的 image.path 必须与本集清单中的图像路径逐字一致，且从分集根目录解析。图像宽、高和摘要也必须与清单及实际 JPG 一致。

labels/coverage.json 记录尚无单页 JSON 的页码及其状态和原因。存在正式 JSON 的页不再重复列为未标注状态。每个列入分集清单的页必须满足以下之一：

- 有且仅有一个 labels/annotations/kwyd-NNNNN.json；
- 在 coverage 文件中有且仅有一个明确状态和原因。

同页不得同时落入多个状态。删除、拆分或合并标注时，同一变更中同步更新覆盖记录。coverage 字段结构和兼容规则由分集清单格式规范及校验工具共同约束。

## Git 跟踪

| 文件 | 跟踪方式 | 规则 |
| --- | --- | --- |
| data/<集>/images/*.jpg、.jpeg | 普通 Git | 跟踪原扫描图原始字节，按分集分批提交，不提交缩略图、裁片或压缩包。 |
| data/<集>/labels/**/*.json | 普通 Git | 只放正式页目、覆盖信息和标注，不放临时识别结果。 |
| data/catalog.json、README、规范和变更记录 | 普通 Git | 内容可审阅、可比较，提交时说明数据影响。 |
| migrations/2.0-to-3.0/ 下的索引、报告和说明 | 普通 Git | 保存首次切换的摘要及核验结果。 |
| migrations/*/attachments/ 和 `*.migration.json.gz` | 不跟踪 | 逐页附件只保留在本地外置卷。后续校改不覆盖首次迁移的附件。 |
| tools/ 下的源代码 | 普通 Git | 只跟踪源文件和必要的小型固定配置。 |
| fonts/ | 普通 Git，超大文件先评估 | 需记录摘要和来源许可，不因 Git 可跟踪就推定可公开分发。 |
| ZIP、7z、tar 等包，缓存、临时文件和构建目录 | 不跟踪 | 可按需在外置工作卷本地生成，不随版本上传。 |

现有原图适合普通 Git 管理。当前单张 JPG 最大约 2 MiB，低于 GitHub 100 MiB 单文件硬限制；每个旧分集约 0.47–1.3 GiB。每个数据提交只加入或修订一个分集，并在该提交推送成功后再推送下一个分集，便于控制单次传输量、核对记录和失败重试。

全套原图约 13 GiB，远高于 GitHub 建议的仓库体量。[GitHub 文档](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)建议仓库低于 1 GiB，并强烈建议低于 5 GiB。采用普通 Git 的前提是维护者接受完整克隆约 13 GiB、继续增加的历史体积，以及完整校验需要读取全量文件。只处理一集时使用 partial clone 和 sparse checkout，只取所需分集。离线使用按标签检出所需分集，在线平台使用按页原始文件。

按现有旧副本测得，图片大小约为：00.总目 470 MiB、子集至亥集每集约 0.79–1.3 GiB、补遗约 0.57 GiB。归并总目到子集后，子集提交约 1.2 GiB。按集单独提交可以让首次推送分批进行，但不会降低完整克隆后的仓库总量。

JPG 是不可变源文件，正常维护以新增分集和新增标注为主。确需替换图片时，普通 Git 会在历史中保留旧、新两个完整二进制对象，因此替换必须有明确的来源纠错依据、旧新 SHA-256 和标注几何复核说明。任何单文件接近 50 MiB 时先评估仓库影响；超过 GitHub 100 MiB 限制的文件不得作为普通 Git blob 提交，应按单文件另行采用 Git LFS 或外部托管并在清单中登记稳定来源。

已发布原图按不可变源文件管理。不要覆盖或重新编码已登记 JPG。确需纠错或替换时，先核对原始来源和 SHA-256，说明替换原因、旧新摘要、受影响页及标注几何复核结果，再在同一变更中更新清单和受影响标注。

.gitignore 忽略数据包、备份、临时、缓存和派生图。忽略规则不得排除 data/<集>/images/ 中的正式扫描 JPG。提交前检查 git status、分集路径和图片摘要，避免把大包、缓存或未核验图片加入提交。

每集的来源记录需包含扫描图和标注的来源及权利状态。没有完成许可核验时，不添加宣称覆盖整仓库数据的 LICENSE，也不在发布说明中写可自由再分发。

## 数据变更流程

1. 确认来源、分集、页码和原文件摘要，并如实登记再分发权利状态。不得将尚未核实的内容标成已获许可，也不得公开发布权利状态为 restricted 的内容。
2. 在一个工作分支中修改图片、相应清单、覆盖记录和受影响的单页 JSON。一个数据提交只能触及一个分集；该集图片和对应清单、标注变更放在同一提交。仅文档或校验工具变更可以单独提交。
3. 变更说明列出分集、页码范围、增删改文件数、标注覆盖变化、图像摘要变化及许可状态。扫描图替换时说明坐标标注是否已复核。
4. 完成一个分集的校验后，先推送这个分集的提交并确认远端成功，再开始推送下一个分集。这样一次网络传输只新增一个分集的数据对象。
5. 合并前运行仓库定义的结构、路径、页码、摘要、JSON 格式和覆盖校验。校验失败时不发布。
6. 数据内容变更通过 Pull Request 审阅后合并。不得强推改写已发布的数据标签或重置已发布的分集版本。
7. 按[版本更新流程](version-update.md)记录正式标签、源提交、分集版本、清单 SHA-256、覆盖范围、权利状态和平台提交。Hugging Face、ModelScope 和腾讯云按清单核对原始文件内容。

按分集提交时，提交标题格式为 data(<集名>): <简短动作>，例如 data(子集): 导入原扫描图。图片、清单和标注文件用明确路径加入暂存区，不用 git add . 批量加入整仓库。

只需处理单集时，可以在外置工作卷上使用 GitHub partial clone 和 sparse checkout：

~~~sh
git clone --filter=blob:none --no-checkout https://github.com/jiaowenjun/kxzd-ocr-dataset.git kxzd-ocr-dataset
git -C kxzd-ocr-dataset sparse-checkout init --cone
git -C kxzd-ocr-dataset sparse-checkout set data/子集 docs
git -C kxzd-ocr-dataset checkout --detach v0.0.2
~~~

该方式只检出所选目录，但 Git 历史仍保留全部已提交分集。要完整校验或打包其他分集，再将对应路径加入 sparse checkout。

## 分集版本

每集独立版本化。新增或修正页面内容、扫描图、标注、覆盖状态或会改变打包内容的清单字段时，递增该集数据版本。文档或工具变更若不改变该集打包内容，不单独递增数据版本。

全书版本写入根目录 VERSION，使用 v<主版本>.<次版本>.<修订号>，与正式 Git 标签一致。分集版本使用不带 v 的三段数字。单独标记分集时使用 ASCII 稳定 ID，标签格式为 dataset-<collection-id>-v<主版本>.<次版本>.<修订号>。
