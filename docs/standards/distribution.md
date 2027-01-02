# 数据集托管与多平台分工规范

## 发布分工

| 平台 | 数据形式 | 主要职责 |
|---|---|---|
| GitHub 仓库 | 原始 JPG、JSON、字体、脚本、Git 标签 | 数据源维护、正式版本、按标签检出 |
| GitHub Releases | 仅保留 v0.0.1 历史附件 | 自 v0.0.2 起停止发布数据包 |
| Hugging Face | 原始 JPG、JSON、元数据、字体 | 国际访问、在线预览、AI 训练 |
| ModelScope | 原始 JPG、JSON、元数据、字体 | 国内访问、在线预览、AI 训练 |
| 腾讯云服务器 | 原始 JPG、JSON、字体 | Web 查看器在线访问、按页加载 |

[GitHub 数据仓库](https://github.com/jiaowenjun/kxzd-ocr-dataset) 是唯一维护源。图片、标注、清单、覆盖状态和字体的修订先在这里完成校验与审阅。其他平台只接收指定来源提交的内容。平台上的纠错意见回到源仓库处理，避免多处分别修改同一页。

[查看器仓库](https://github.com/jiaowenjun/kxzd-dataset-viewer) 维护 Web 与桌面程序、应用发布及部署配置。腾讯云的数据目录按页提供原图、标注和字体。更新时先核对目标文件，再切换清单，避免查看器读取到尚未上传的页面。应用版本与数据版本分别记录。

查看器仓库的 GitHub Releases 和未来启用的 Gitee Releases 用于发布 Web 与桌面应用产物。应用发布不受数据仓库停发 ZIP 的影响。

单页 3.0 的逐页对照索引和核验报告保存在源仓库 `migrations/2.0-to-3.0/`。迁移附件只在本地外置卷保留，不上传 GitHub、数据平台或查看器服务器。分集和平台预览只读取 `data/` 内的正式文件。旧快照可从 Git 历史读取。

## 在线数据集

[Hugging Face](https://huggingface.co/datasets/jiaowenjun/kxzd-ocr) 的默认分支为 `main`，[ModelScope](https://modelscope.cn/datasets/jiaowenjun/kxzd-ocr) 的默认分支为 `master`。两边都从仓库根目录提供以下文件，目录名沿用源仓库。

~~~text
README.md
data/
├── README.md
├── catalog.json
└── <集名>/
    ├── README.md
    ├── manifest.json
    ├── images/
    │   ├── <原始文件名>.jpg
    │   └── metadata.jsonl
    └── labels/
        ├── coverage.json
        └── annotations/kwyd-NNNNN.json
fonts/
├── README.md
├── SHA256SUMS
├── kxzd-wyd-{large,small}.ttf
└── guji-large.ttf
docs/specs/
~~~

- 直接使用稳定路径。正式版本通过平台标签或提交号固定。默认分支不按版本号重复复制目录，不混入 ZIP、旧压缩包摘要、工作缓存、开发脚本或查看器。
- 两个在线数据平台同步原图、标注、元数据、配套格式说明及字体。在线数据集的根目录卡片和每集的 `metadata.jsonl` 由发布工具生成，不写回源仓库。
- 同步 `fonts/README.md`、`fonts/SHA256SUMS` 和清单内的大小字 TTF。只发布合并版小字，三分面源字体存放在外置工作卷。两个平台的旧大字地址 `fonts/guji-large.ttf` 与 `fonts/kxzd-wyd-large.ttf` 内容相同。所有分集共用同一份字体，不按集复制。字体原件由 GitHub 数据仓库维护，腾讯云按查看器需要部署字体。使用前请阅读字体来源和许可说明。
- 每集使用 `catalog.json` 的稳定 ID 作为配置名，如 `zi`、`chou`、`buyi`。根目录 README 的 YAML `configs` 只选中对应的 `data/<集名>/images/*`，其中只放原图和 `metadata.jsonl`。首个分集为默认配置。单一 `train` 划分供平台加载，未划定训练、验证或测试样本。不得将标注文件、清单、说明、字体当作训练行。
- 数据卡片标明全书版本和 GitHub 标签。离线使用可从对应标签检出需要的分集和字体。旧版 [v0.0.1 附件](https://github.com/jiaowenjun/kxzd-ocr-dataset/releases/tag/v0.0.1) 只对应当时的数据。

## 按页预览

每张有图的扫描页生成一行 JSON，顺序与该集清单一致。缺图页仍保留在 `manifest.json`，不生成空图片或预览行。没有来源的分集不发布空配置。

ModelScope 的数据集介绍按分集提供原图和标注的直达链接，优先选择有图且有标注的页面。平台自动生成的“数据预览”可能滞后，验收时分别检查直达链接和预览页面，确认后者已显示当前分集及字段。

| 字段 | 生成与解释 |
|---|---|
| `file_name` | 图片相对于 `metadata.jsonl` 的路径，平台加载后成为 `image` 列。 |
| `page_id`、`page`、`collection` | 全书稳定页 ID、原书页码、所属分集名。平台行号不作为页码。 |
| `width`、`height` | 原图像素尺寸。 |
| `has_annotation`、`annotation_path` | 是否有单页标注及标注相对于图像目录的路径。没有标注时路径为空。标注内的 `image.path` 仍以分集根目录为基准。 |
| `text` | 原样复制单页标注的 `transcription`，保留空白、换行和异体字。无标注时为空。 |
| `transcription_status`、`layout_status` | 有标注时保留转写和版面几何状态。无标注时转写状态取自覆盖记录，版面状态为空。 |

`first` 表示初次转写，`machine_proposal` 表示机器候选。标注文件存在与人工核验完成是两个不同的状态。`unannotated`、`pending` 都不能作为纸面空白的依据。`blank` 表示纸面已经人工确认为空白，但仍没有正式单页 JSON。完整框线、文字位置、阅读顺序及人工核验状态以单页 JSON 为准，叠加显示交由查看器。

## 平台可用性差异

如果平台明确撤回原图，在发布工具的 `UNAVAILABLE_IMAGES` 中按平台和稳定页 ID 登记原因。仅在对应平台的导出副本中将该页设为 `image_status=not_available`、`image=null`，填写 `image_note` 并跳过图片和预览行。保留页目与允许托管的标注，卡片列出差异和实际数量。校验时先验证未经改写的源清单，再与该平台的导出清单比对。其他未登记的缺失或摘要差异必须查明后再发布。

ModelScope 在[平台提交 e26c239](https://www.modelscope.cn/datasets/jiaowenjun/kxzd-ocr/commit/e26c2390d35a06f110df2e2b7a06ad59164ba8dc)中撤回酉集 `kwyd-05781` 的原图。对应 `v0.0.1` 的在线数据中，ModelScope 有 7,657 张图，酉集 773 张。GitHub 和 Hugging Face 有 7,658 张图，酉集 774 张。两份在线数据均有 6,824 份单页标注。

`v0.0.5` 发布时已重新上传该图并核对公开下载的 SHA-256，随后 ModelScope 在[提交 d54ec2b](https://www.modelscope.cn/datasets/jiaowenjun/kxzd-ocr/commit/d54ec2b4f95c39d7db1749a0d618375e70ef9d3b) 中再次撤回原图。2026-12-31，ModelScope 管理员在[提交 924157b](https://www.modelscope.cn/datasets/jiaowenjun/kxzd-ocr/commit/924157b634ae633d96b0242d80289b04e5dd99ec) 中恢复第 5781 页原图。自 v0.1.0 起该页重新列入酉集清单和预览索引，两个平台均提供 7,658 张图和 7,658 份标注。发布前同时核对默认分支最新提交和数据卡片所在提交，注意两者之间仅涉及图像的变更。

## 更新与验收

1. 使用同一个来源提交构建各平台数据。遵循[数据集版本更新流程规范](version-update.md)，执行[数据校验与在线同步](../guides/release-process.md)，先核对全书页 ID、原图、标注、覆盖状态、字体及权利记录。
2. 从清单生成预览数据。普通修订按文件摘要增量同步。修改一页转写通常只影响该页 JSON 和该集元数据。补标还需更新 `coverage.json`，变更分集版本还需更新 `manifest.json`。重发原图只限经核实的原图修正。
3. 先上传文件，后更新依赖它们的索引和说明。首次迁移先验证一个分集。禁止用增量目录做远端全量删除同步。废弃文件应核对具体路径后单独删除，保留平台管理文件。
4. 逐项核对远端文件名、大小和摘要。普通 Git 文件按 Git blob ID 核对，LFS 文件按内容 SHA-256 核对。对每个配置核对预览行数并抽样核对图片、页 ID、转写及标注路径。区分“上传完成”和“平台预览构建完成”。
5. 正式发布时记录全书版本、各分集版本、来源提交、两平台发布提交、清单摘要和权利状态。仅修订托管布局时沿用已有内容版本。不得移动已发布的正式标签。平台默认许可模板不构成扫描图、标注或字体已获授权的证明。

参考资料包括 [Hugging Face ImageFolder](https://huggingface.co/docs/datasets/image_dataset)、[Hugging Face 数据集配置](https://huggingface.co/docs/hub/datasets-manual-configuration)、[ModelScope 图片数据集](https://www.modelscope.cn/docs/datasets/examples/image-dataset)和 [ModelScope 上传文档](https://www.modelscope.cn/docs/datasets/upload)。
