# KXZD v5 分层基准

本目录把页面重建拆为三个可核查层次。实验使用 KXZD v0.0.2 的冻结标签、扫描摘要和已有的两个独立训练运行，结果文件保存在 [`../results`](../results)。脚本不会把逻辑格位 F1 当作像素重建准确率，也不会把历史 OCR 缓存当作严格 held-out 模型结果。

## 实验层次

| 层次 | 问题 | 监督 | 主要指标 |
| --- | --- | --- | --- |
| Image alignment | 字符和版框落在什么物理位置 | 版框与字符像素框 | frame IoU、edge MAE、pixel-box F1 at IoU 0.50 |
| Editable composition | 字符如何按古籍规则组织 | cell、grid、reading order、blank、circle、frame group | occupied-slot F1、Kendall tau、circle F1、boundary F1、exact-group F1 |
| Text reconstruction | 印刷的是什么字符 | Unicode/PUA 字符串与格位 | joint text-and-slot F1、CER |

扫描 baseline 的执行顺序是先由投影定位内框，再把内框校准为规则网格，最后解码文字与关系。`stages.py` 将这个流程的输出分开报告。当前 760 个候选格位的组成由 `candidate-breakdown.json` 固定记录。每个八大列含 95 个候选，全部候选由 384 个普通半格、192 个居中半格和 184 个整格大字组成。

## 已执行结果

| 范围 | 指标 | v5 实测 |
| --- | --- | --- |
| 800 页历史正文缓存，拒识保留 | CER | 28,701 / 214,449 = 13.38%，页 bootstrap 95% CI [12.91%, 13.86%] |
| 72 页非空版心，给定版心框 | CER | 356 / 625 = 56.96% |
| 411 页人工核验边线 | frame IoU、edge MAE | 0.927、32.34 px |
| 160 页测试图像，种子 17 / 29 | occupied logical slot F1 | 0.934 / 0.934 |
| 同上 | pixel-box F1 at IoU 0.50 | 0.102 / 0.103 |
| 同上 | joint text-and-slot F1 | 0.390 / 0.386 |
| 同上 | exact group F1 | 0.370 / 0.359 |
| 同上 | body CER | 63.25% / 63.16% |
| 同上 | page-mean Kendall tau | 0.995 / 0.996 |
| 1,421 个配对小字格，143 页 | base Song / Wuyingdian foreground Dice | 0.253 / 0.350 |
| 同上 | paired delta median，page-bootstrap 95% CI | 0.0877，[0.0909, 0.1033] for page mean |

字体统计的配对检验为 Wilcoxon signed-rank `p=8.50e-163`，正差值符号检验 `p=4.53e-151`。这些检验只描述本抽样和共享裁切下的 foreground-shape similarity，不证明字体质量，也不能排除字体制作用到同源扫描。

测试页分布分析见 [`distribution.json`](../results/distribution.json) 和 [`distribution.csv`](../results/distribution.csv)。它以冻结的 top-1,024 训练词表外比例作为低频代理。种子 17 和 29 都显示低频比例与 CER 正相关、与联合 F1 负相关，框组复杂度也与 CER 正相关、与联合 F1 负相关。这是探索性页级相关，不能解释为因果效应。

## 重算

所有临时文件写入 `/Volumes/GujiOCR-Work`。运行前核对移动硬盘挂载和空间，不使用本机 `/tmp`。

```sh
set -eu
df -h /Volumes/GujiOCR-Work
export TMPDIR=/Volumes/GujiOCR-Work/kxzd-ocr-dataset/tmp/kxzd-v5.XXXXXXXX
mkdir -p "$TMPDIR"
export TMP="$TMPDIR" TEMP="$TMPDIR" XDG_CACHE_HOME="$TMPDIR/cache"
export GUJI=/Users/jwj/workspace/kxzd/guji-ocr
export PYTHONDONTWRITEBYTECODE=1
Q=/Volumes/GujiOCR-Work/var/venvs/scan-grid/bin/python

"$Q" docs/research/v5/benchmark/evaluate.py
"$Q" docs/research/v5/benchmark/verify.py
"$Q" docs/research/v5/benchmark/stages.py
"$Q" docs/research/v5/benchmark/analyze_v5.py
```

`evaluate.py` 使用已保存的 `out17.npz` 和 `out29.npz` 重新解码，`verify.py` 对正文距离、两个种子、框匹配、框组、圈和读序进行复核。重新训练仍需 126 服务器上的两张 TITAN Xp，命令与硬件说明保留在 [`protocol.md`](protocol.md)。

## OCR 缓存的证据边界

13.38% 来自历史 `paddle-onnx-original` 缓存。论文将它命名为 `retrospective cached OCR evaluation`。缓存可能参与过制稿，模型是否见过这些页面无法由当前记录排除。它与扫描重建 CNN 是两条实验链路，不能用于证明本文 CNN 的 held-out OCR 性能。
