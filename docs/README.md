# 文档导航

- [单页标注格式 2.0 及其扩展](specs/kangxi-ocr-dataset-format.md)定义现行 JSON 和校验规则。
- [2.0 只读查询视图](specs/annotation-view-2.0.md)说明信息保留评估、按位置与属性筛选的用法和全书验证结果。
- [3.0 候选文件与迁移附件](specs/annotation-v3-migration.md)说明并行导出、独立读取、全书对账和恢复 2.0 原件的操作。
- [单页 JSON 标注规范改进提案（3.0 讨论稿）](specs/kangxi-page-annotation-3.0-proposal.md)记录全书分类审计、卷首实例、下游任务与迁移验收方案。
- [数据集版本更新流程规范](standards/version-update.md)覆盖来源冻结、单页重导、字体构建、版本和发布验收。
- [v0.1.0 更新记录](changelog/v0.1.0.md)记录卷首特殊版式、非正文页、全书覆盖和字体更新。
- [v0.0.5 更新记录](changelog/v0.0.5.md)记录鱼尾栏核验状态修订和小字宋体迁出。
- [v0.0.4 更新记录](changelog/v0.0.4.md)汇总六页转写与字体变更，另见[发布执行记录](guides/release-plan-v0.0.4.md)。
- [v0.0.3 更新记录](changelog/v0.0.3.md)记录人工确认空白页和覆盖状态修订。
- [v0.0.2 更新记录](changelog/v0.0.2.md)列出三处校订、分集版本和字体变动。
- [数据集托管与多平台分工规范](standards/distribution.md)定义五个平台的职责、预览结构和发布验收。
- standards/ 放目录、Git 跟踪、存储和维护规则。
- specs/ 放页面 ID、分集清单、单页标注和校验格式。
- guides/ 放导入、标注、校验和在线同步流程。
- changelog/ 登记数据内容和数据包版本变更。

当前分集数据位于 data/，字体位于 fonts/。历史迁移只保留与新分集目录和标注格式相符的规范，查看器源码不放入本仓库。

文档路径和示例使用仓库相对路径，不写开发机绝对路径、私人服务器路径或本地符号链接目标。
