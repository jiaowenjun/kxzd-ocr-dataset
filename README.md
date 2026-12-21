# 《康熙字典》OCR 数据集

本仓库维护《康熙字典》武英殿本扫描原图、正式页面标注、格式规范、字体来源信息、校验和分集数据包。Web 查看器与桌面应用由独立的 [kxzd-dataset-viewer](https://github.com/jiaowenjun/kxzd-dataset-viewer) 仓库维护。

## 目录导航

- [分集目录与 Git 跟踪规范](docs/standards/dataset-layout-and-git.md)
- [分集清单与路径规范](docs/specs/collection-manifest.md)
- [数据目录说明](data/README.md)
- [字体目录说明](fonts/README.md)
- [工作区存储规范](docs/standards/data-storage.md)

数据按子集、丑集、寅集、卯集、辰集、巳集、午集、未集、申集、酉集、戌集、亥集、補遺和備考分开维护。每集有自己的清单、标注覆盖记录和图片目录，可以独立打包。

原扫描 JPG、标注、清单、规范和脚本由普通 Git 跟踪。图片按分集分批提交，正式原图原则上不改写。完整仓库约 13 GiB，会超过 GitHub 强烈建议的 5 GiB 仓库规模，因此维护者优先使用分集稀疏检出；完整克隆仍需下载全量图像。

当前仓库从空仓库建立规范骨架。实际数据迁入前，按以上规范完成路径转换、全量校验和分集核对。
