# KXZD v7 双语论文修订稿

[中文 PDF](KXZD-v7-zh.pdf) · [英文 PDF](KXZD-v7.pdf) · [中文 LaTeX](paper-zh/main.tex) · [英文 LaTeX](paper/main.tex) · [审稿意见原文](review/expert.md) · [逐条回应](review/response.md)

[修订大纲](outline.md) · [复算协议](benchmark/protocol.md) · [独立质量审计方案](benchmark/quality-audit-protocol.md) · [复算输入校验和](benchmark/inputs.sha256) · [v7 工件校验和](artifacts.sha256)

本版根据主审对 v6 的意见逐条修订。页面 362 的校改关系被明确限定为随稿演示的整段检索别名，并非正式页标注。新增相关资源对照和证据层次表，补足 CNN 结构与解码细节，说明几何参考人群差异，并分别列出可访问范围与许可状态。

两项核心限制仍然存在。105 页概率样本尚未完成独立盲标和裁决，扫描、转写标注、字体的复用许可也仍未核实。因而本稿不报告残余标注错误率，不把该资源称为开放数据集。

| 内容 | 稿件位置 | 固定材料 |
| --- | --- | --- |
| 相关资源任务单位与五层证据关系 | 第 2–3 节 | 论文中的对照表与字段说明 |
| 覆盖状态、Unicode 统计和版框参考来源 | 第 4、6、7 节 | [发布审计](results/release-audit.json)、[UCD 元数据](results/ucd-metadata.json) |
| CNN 基线、地址约束、分集与结构误差 | 第 8 节 | [逐页结果](results/review-audit-pages.csv)、[汇总](results/review-audit.json)、保存预测与检查点 |
| 105 页概率样本及其适用总体 | 第 6 节 | [抽样设计](results/audit-design.csv)、[图像清单](results/audit-images.csv) |
| 312、349、362 页案例 | 第 9 节 | [案例记录](results/case-312.json)、[PUA 记录](results/case-349-pua.json)、[整段检索演示](results/case-362.json) |
| 访问范围与权利限制 | 第 10 节 | 论文表 8 与[审稿逐条回应](review/response.md) |

## 校验与编译

从本目录执行以下命令。构建临时目录和缓存均位于移动工作盘，PDF 输出则写回本目录。

```sh
set -eu
WORK=/Volumes/GujiOCR-Work/kxzd-dataset
df -h "$WORK"
test -d "$WORK/tmp"
export TMPDIR="$(mktemp -d "$WORK/tmp/kxzd-v7.XXXXXXXX")"
export TMP="$TMPDIR" TEMP="$TMPDIR" XDG_CACHE_HOME="$TMPDIR/cache"
mkdir -p "$TMPDIR/cache" "$TMPDIR/build/en" "$TMPDIR/build/zh"
shasum -a 256 -c benchmark/inputs.sha256
(cd paper && tectonic -k -r 1 -o "$TMPDIR/build/en" main.tex)
(cd paper-zh && tectonic -k -r 1 -o "$TMPDIR/build/zh" main.tex)
cp "$TMPDIR/build/en/main.pdf" KXZD-v7.pdf
cp "$TMPDIR/build/zh/main.pdf" KXZD-v7-zh.pdf
```

`Q`、Unicode 18.0.0 UCD 路径和 Python 环境见[复算协议](benchmark/protocol.md)。工件摘要覆盖 v7 内论文源文件、图表、脚本、输入和结果。当前 v7 尚未提交或推送，摘要用于校验本目录中的固定文件，不替代公开仓库版本号。
