# KXZD 第四版实测基准

实验于 2026-12-22 至 23 日完成。[设计](protocol.md) · [固定划分](../results/split.csv) · [逐页计分](../results/pages17.csv) · [双种子结果](../results/reconstruction.json) · [缓存与版心等汇总](../results/summary.json) · [复算记录](../results/verification.txt)

## 数值和解释

| 有效范围 | 指标 | 实测 |
| --- | --- | --- |
| 800 页缓存正文，拒识保留 | CER | 28,701 / 214,449，13.38%，页重抽样 95% 区间 12.91% 至 13.86% |
| 747 页返回结果 | CER | 27,848 / 213,596，13.04% |
| 72 页非空版心，给定框 | 新推理 CER | 356 / 625，56.96% |
| 411 页人工核验边线 | 投影定位 IoU、四边 MAE | 0.927、32.34 px |
| 160 页扫描重建，种子 17 / 29 | 逻辑占用格 F1 | 0.934 / 0.934 |
| 同上 | 物理格检测 F1，IoU ≥ 0.50 | 0.102 / 0.103 |
| 同上 | 文字和逻辑格同时正确 F1 | 0.390 / 0.386 |
| 同上 | 完整框组 F1、圈 F1 | 0.370 / 0.359、0.783 / 0.742 |
| 同上 | 正文 CER | 63.25% / 63.16% |
| 同上，159 页有至少两个匹配格 | Kendall tau 逐页均值 | 0.995 / 0.996 |
| 143 页 1,421 格 | 宋体、武英殿小字平均前景 Dice | 0.253、0.350 |

- 正文缓存为 2026-12-12 的 paddle-onnx-original，签名 b7b9a06a45d3a4112585f0a6066b658565d060141199799b3d73e07b78d58cae。所有记录按页号、来源和清单摘要复查。53 个拒识记录均为未找到连贯小字序列。已保存去空白预测 ocr.json.gz，可独立复算编辑距离。缓存可能参与制稿，算法或模型曾否接触本批页面不能排除。该项没有重跑 800 页推理。
- 版心单行识别独立使用 PP-OCRv6_medium_rec.onnx，SHA-256 为 b5f16087b9521f741b1045b66fa71a5c66af00ccb9c818e5946c7c6a5a4b0fb5。只对非空参考区域计分。未测版心存在性检测，未将版心合并进正文。
- 160 页含 41,181 个实例与 41,204 个参考标量。两种字号的框均为格框。按 IoU 降序一一匹配，中心距离按参考格面积平方根归一。逻辑地址为四元组。格位匹配不考察文字或像素。文字联合指标要求格位和字符串全同。框组只匹配有序成员，不评价开口朝向或实际书名语义。補遺无圈，合并测试的圈召回率只来自亥集，補遺上的假阳性仍参与精确率。指标定义见 evaluate.py。
- 读序只对共同格比较，漏格另计。160 页参考回读核对正文串、格数与组数。示例 JSON 的 objects 为逻辑框、文字、类别、像素框。1 到 5 依次为空格、普通字、起框、续框、圈。第 6863 页为面板中最小页号。预测不读取参考坐标，绘图使用相同窗口。图中框线为标记示意。
- 类别 0 是非格或字表外类别，角色头和文字头分别判定。固定候选不涵盖格外抬头等所有形态。预测框按整框均分，能产生大约半格的系统偏移。低像素 F1 与较高的逻辑 F1 可以并存。两次训练不支持估计跨版本方差。
- summary.json 的文本数组依次为页数、总距离、参考长度、比值、95% 两端。几何数组为页数、平均 IoU、平均 MAE。audit.json 的分布数组为均值、最小值、P10、中位数、P90、最大值。置信区间均按页重抽 2,000 次，固定种子 1729。页位置以原书编号为准，格内序号从零开始。

## 重算与重训

使用 v0.0.2（32b78660adcf36ea01873a7705c3bbb4bd131394）完整仓库，保留 docs/research/v4 路径。工作树后续的空白页登记不影响单页标签和字体。建议在独立的外置副本重跑，程序会覆盖对应结果文件。原图和字体按仓库清单取得，实验包不代发它们。依赖 Python 3.13、numpy 2.5.5、scipy 1.18.1、cv2 5.1.0、Pillow、fontTools，版心另需 onnxruntime 1.32.0。完整审计和早期缓存需要有权访问的 guji-ocr 工作区及其历史。用包内预测复核无需 126、原始缓存或模型。

从仓库根目录准备外置临时目录。先核对实际挂载与空间，缺盘时停止。

~~~sh
set -eu
df -h /Volumes/GujiOCR-Work
test "$(cat /Volumes/GujiOCR-Work/.guji-ocr-work-volume)" = 'guji-ocr work volume v1'
export TMPDIR="$(mktemp -d /Volumes/GujiOCR-Work/kxzd-ocr-dataset/tmp/kxzd-v4.XXXXXXXX)"
export TMP="$TMPDIR" TEMP="$TMPDIR" XDG_CACHE_HOME="$TMPDIR/cache" PYTHONDONTWRITEBYTECODE=1
export GUJI=/Users/jwj/workspace/kxzd/guji-ocr
export V="$PWD/docs/research/v4"
export Q=/Volumes/GujiOCR-Work/var/venvs/scan-grid/bin/python
cd "$V/benchmark"
"$Q" verify.py
"$Q" evaluate.py
~~~

verify.py 对 800 页再次计算正文编辑距离。两次训练的所有 160 页使用完整框对矩阵复查检测匹配，枚举逆序对复查 tau，复查圈、框组及重建文字编辑数。evaluate.py 使用保存的 out17.npz 和 out29.npz 重新解码，生成逐页指标及区间。复算已通过。重建运行顺序如下。

~~~sh
"$Q" split.py
"$Q" audit.py
"$Q" prepare.py
"$Q" ocr.py
cp "$TMPDIR/ocr.json.gz" ../results/
"$Q" fold.py
"$Q" fonts.py
"$Q" report.py
"$Q" interchange.py
"$Q" collections_table.py
~~~

本次 126 使用两张 NVIDIA TITAN Xp、PyTorch 2.5.1+cu124、NumPy 1.26.4。将 train.py、run.sh 与本次 prepare.py 输出的 tiles.npz 放到双卡机器独立工作目录。设置 PYTHON 为该机 PyTorch 解释器并在该目录运行 bash run.sh。输入包只含 32×32 图块、训练和验证标签、测试候选形态及分区。测试角色及文字标签清零。输入摘要 094357759c4b44bd740dc143210648e35a8355cb3670ec777f3d4930d9af7fe4，本机和 126 一致。两卡各跑一个固定种子，验证候选角色和已知文字同时命中的 F1 选择第 10、12 轮。权重为 state_dict。回收 out*.npz、log*.json 与 net*.pt 至 results 后运行 evaluate.py、verify.py。不同 GPU 或软件版本可能产生数值变化。

图 1、4、6 用 diagram.py graph hist compare 生成，绘图依赖本机宋体。图 5 来自 fonts.py。图 2、3、7、8 沿用 v3 同一版原图样例，已附在源码包。基础统计沿用同版 inventory 目录，Unicode 文件须取 18.0.0 最终版 Blocks.txt 与 PropList.txt。调用方式见 count.py 文件头，传入仓库根、UCD 目录和新的输出目录，另以 outlines.py 比对字形。源稿审核的提交固定在 f486dcfee0f5e22f86c79d84ac879a6de250a5c6。
