# 《康熙字典》OCR 数据集

本仓库维护《康熙字典》武英殿本扫描原图、正式页面标注、格式规范、字体来源信息、校验和分集数据包。Web 查看器与桌面应用由独立的 [kxzd-dataset-viewer](https://github.com/jiaowenjun/kxzd-dataset-viewer) 仓库维护。

## 数据访问

按页在线查看和加载请使用 [Hugging Face](https://huggingface.co/datasets/jiaowenjun/kxzd-ocr) 或 [ModelScope](https://modelscope.cn/datasets/jiaowenjun/kxzd-ocr)。全书版本见 [VERSION](VERSION) 和 [Git 标签](https://github.com/jiaowenjun/kxzd-ocr-dataset/tags)。从 v0.0.2 起不再发布 GitHub Releases 附件。需要离线使用时可按标签[只检出所需分集](docs/standards/dataset-layout-and-git.md#数据变更流程)。

## 目录导航

- [数据集版本更新流程规范](docs/standards/version-update.md)
- [v0.0.2 更新记录](docs/changelog/v0.0.2.md)
- [数据集托管与多平台分工规范](docs/standards/distribution.md)
- [分集目录与 Git 跟踪规范](docs/standards/dataset-layout-and-git.md)
- [分集清单与路径规范](docs/specs/collection-manifest.md)
- [页面 ID 规范](docs/specs/page-identity.md)
- [单页标注格式](docs/specs/kangxi-ocr-dataset-format.md)
- [数据校验与在线同步](docs/guides/release-process.md)
- [数据目录说明](data/README.md)
- [字体目录说明](fonts/README.md)
- [工作区存储规范](docs/standards/data-storage.md)

数据按子集、丑集、寅集、卯集、辰集、巳集、午集、未集、申集、酉集、戌集、亥集、補遺和備考分开维护。每集有自己的清单、标注覆盖记录和图片目录，可以独立打包。

原扫描 JPG、标注、清单、规范和脚本由普通 Git 跟踪。图片按分集分批提交，正式原图原则上不改写。完整仓库约 13 GiB，会超过 GitHub 强烈建议的 5 GiB 仓库规模，因此维护者优先使用分集稀疏检出；完整克隆仍需下载全量图像。

当前已迁入 13 个有数据分集，共 7,738 个页目、7,658 张扫描原图和 6,824 份单页标注。備考目录已预留，但旧数据没有可核对来源，暂不加入数据索引。迁移来源、页码和摘要由 tools/migrate_legacy_layout.py 处理，全量结构和摘要检查由 tools/check_collections.py 处理。

发布前在外置工作卷运行 python3 tools/check_collections.py，再按[数据校验与在线同步](docs/guides/release-process.md)分别生成两个平台的增量文件。
