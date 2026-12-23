# KXZD v6 双语论文工作稿

[中文 PDF](KXZD-v6-zh.pdf) · [英文 PDF](KXZD-v6.pdf) · [主审终稿原文](review/expert.md) · [逐条回应](review/response.md)

[中文 LaTeX](paper-zh/main.tex) · [英文 LaTeX](paper/main.tex) · [修订大纲](outline.md) · [复算命令与输入输出](benchmark/protocol.md) · [独立复标方案](benchmark/quality-audit-protocol.md)

论文以武英殿本《康熙字典》的原页回查为主线。第 362 页“事”条贯穿摘要、联合标注图、JSON 示例和校勘检索。两稿各 11 页，采用相同页码和图表编号。v5 及此前稿件保留原样。

| 需要核对的内容 | 稿件位置 | 配套记录 |
| --- | --- | --- |
| 数据契约、目录状态、几何来源、Unicode 18.0 | 第 2 至 5 页 | [全库结果](results/release-audit.json) · [单个字格与实例示例](results/minimal-page-362.json) |
| 字体抽样与两向聚类区间 | 第 5 至 6 页 | [配对结果](results/font-cluster-stats.json) |
| 固定格位、同址配对、分集、表内外和结构误差 | 第 6 至 8 页 | [汇总](results/review-audit.json) · [320 行逐页计数](results/review-audit-pages.csv) |
| 框组、私用字与六字校文回查八格 | 第 9 至 10 页 | [312 页](results/case-312.json) · [349 页](results/case-349-pua.json) · [362 页](results/case-362.json) |
| 复标准备 | 第 5 页 | [105 页管理清单](results/audit-design.csv) · [仅含图像索引的盲标清单](results/audit-images.csv) |

本稿描述数据集 v0.0.3，基准沿用 v0.0.2 的冻结图像面板和两个已训练种子的预测。本次重新解码与复算，没有新增训练。160 个测试页的 41,181 个占用格没有独立墨迹框。表 5 只评价导出格框的一致性。参考版框投影使用测试标注，历史缓存 OCR 的暴露情况不明，两项均只作诊断。

**定稿前仍需补证。** 独立人工复标与裁决尚未执行。扫描图、转写标注、字体的许可仍待分别核验。网上版“考證”与原格的关联是本次检索演示，未改动底本或发布标注。

## 配图与编译

图 2 和图 5 的书名框沿用查看器的圆角比例，半径为小字格宽的 0.3 倍，跨栏处保留开口。若需重绘，在 v6 目录运行 `python benchmark/title_figures.py`。脚本使用 Pillow 13、仓库字体、系统宋体 Songti.ttc 和第 362 页扫描图，沿用 v5 的双语图版和第 6863 页标注与预测记录。已生成的配图可直接用于编译。

本次以 Tectonic 0.17.0 编译。先按[复算协议](benchmark/protocol.md)准备外置卷临时目录与缓存。在 v6 目录分别运行以下命令，生成的 PDF 在外置临时目录中。

```sh
mkdir -p "$TMPDIR/en" "$TMPDIR/zh"
(cd paper && tectonic -k -r 1 -o "$TMPDIR/en" main.tex)
(cd paper-zh && tectonic -k -r 1 -o "$TMPDIR/zh" main.tex)
```
