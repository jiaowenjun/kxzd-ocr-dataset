# KXZD v5 论文大纲

拟题为 **KXZD: A Page-Linked Dataset for Hierarchical Reconstruction of the Wuyingdian Kangxi Dictionary**。中文题名为 **《KXZD：支持武英殿本〈康熙字典〉分层原页复原的图文关联数据集》**。

## 1. 引言：从可搜索文本回到原始页面

以校改后的引文容易检索、却难以定位原刻页面为切入点。提出研究问题：古籍数据集如何同时保留“印刷了什么、印刷在哪里、版式如何组织文字”三种证据。说明 1:1 数字化复原的重要性。数字化复原不仅要恢复字符串，还要保留原刻行款、字格、书名框、圈注、版心和可回查的原始位置。明确本文发布的是数据集和分层 benchmark，不是新 OCR 模型。

## 2. 古籍 OCR 与版式识别的相关工作

按任务比较古籍 OCR、中文文档布局分析、历史印刷文献数字化和字体复刻。说明普通 OCR 主要输出字符序列，已有布局数据集常把文本、框线、阅读顺序和特殊标记拆成不相连的任务。强调 KXZD 的优势是 page-linked evidence 和多样标注。

## 3. Page-linked Evidence Model

定义五层证据。

1. Original witness，原始扫描页及页号、版心和物理框。
2. Text layer，正文和版心识别字符串，包含 Unicode、PUA 和多标量单元格。
3. Layout layer，大小字、逻辑格位、读序、显式空格、圈、框组和跨栏关系。
4. Editorial layer，校改、构形说明和外部版本的链接。
5. Traceable digital edition，`.gj` 源稿、提交历史、哈希和可定位页面。

区分 `cell`、`printed occurrence`、`glyph variant`、`character identity` 和 `observed glyph position`。定义 occupied cell 与 recorded occurrence 的双射只适用于标注对象，不把一个单元格等同于一个 Unicode scalar。明确书名框是视觉关系，不自动等同于书目实体。

## 4. 数据集来源与标注对象

说明武英殿版扫描清晰、汉字字符覆盖广、包含 Unicode 未覆盖的古籍生僻字、同时具有大字、小字、带圈大字、带框小字、版心文字和显式空格。逐项描述页面结构、正文行款、单字定位、文字格式和 OCR 标注。报告 6,824 个标注页、6,823 个初校页和第 26 页草稿。给出页面、列、格、组、圈、版心和 PUA 的统计。

## 5. `.gj` 逻辑排版规则

根据 `gj-syntax-guide.md` 解释大列流式、小字组均式。每页八大列，每列十二大字格，大字占两个小字高度，小字组在两个小列中均分。说明显式空格、圈、书名框、强制换列和抬头语法。强调规则网格是逻辑版式先验，不等于扫描中的真实物理几何。

## 6. 两阶段校对与页面复原流程

### 6.1 阶段一，恢复逻辑排版

从校对好的 `.gj` 草稿经过 `inline-tokens.ts`、`gj2ir.ts`、`auto-flow.ts` 生成逻辑渲染图。说明 `flushSmall`、`addLarge`、`rowCap`、`largeRows` 和源文本回映射。

### 6.2 阶段二，恢复物理位置

把逻辑渲染图和扫描图并排对照。以内框细框线调整比例和尺寸，再用扫描版框四边形格点校准字符框。引用 `page-frame.ts`、`scan-grid.ts`、`use-page-previews.ts`、`build_samples.py` 和 `spine-editor.js`。将理想格位与观察字形物理框分别存储。

### 6.3 对训练古籍复合识别模型的意义

逻辑排版先验减少直接检测面对的组合空间。物理校准负责倾斜、非矩形版框和局部漂移。数据集可以训练并评测“版式识别 + 文字识别”的复合模型，并支持 1:1 原页排版还原。

## 7. 人工标注、审核与质量边界

描述一人标注、一人审核、机器版框和字格经审核评估后才标记初校。区分 `machine-proposed`、`human-reviewed`、`human-corrected` 和 `human-verified`。用 guji-ocr 历史中的版框和字格修复提交作为可追溯证据。报告 411 页四边人工核验几何证据。明确不能从提交数推断独立审核人数、错误率或双盲一致率。折口未独立审核，119 页复标为待完成。

## 8. 统计、长尾、Unicode 和字体复刻

给出所有类别标注数量、页面共现和长尾分布。按 Unicode 平面报告属性覆盖、正文出现和字体映射三个分母。报告 48,656 个统一表意文字、189 个 PUA 值，并用页面、格位和裁片示例说明无法显示的生僻字。字体实验采用同格扫描、宋体和武英殿字体，报告 foreground-shape similarity、配对差值、bootstrap 区间和统计检验，避免把 Dice 叫成字体质量。

## 9. Benchmark 设计与结果

### 9.1 数据划分

子至酉训练 5,421 页，戌验证 602 页，亥集 473 页和補遺 327 页测试。说明这是 collection-level generalization。图像运行使用 400 页训练 panel、48 页验证和两个测试集合各 80 页。

### 9.2 分层任务表

| 层次 | 问题 | 监督 | 指标 |
| --- | --- | --- | --- |
| Image alignment | 字符在哪里 | frame 和 pixel boxes | IoU、edge MAE、pixel-box F1 |
| Editable composition | 字符如何组织 | cells、grid、order、marks | slot F1、tau、group F1 |
| Text reconstruction | 印刷了什么 | Unicode/PUA spans | CER、joint F1 |
| Visual reconstruction | 页面如何呈现 | fonts、grid、frame、marks | shape similarity 和结构指标 |

### 9.3 结果解释

逻辑占用格 F1 约 0.934，像素框 F1 约 0.102，联合文字格位 F1 约 0.386--0.390。解释候选格位强先验和物理偏移造成的差异。保留 63.16--63.25% scan CNN body CER，并保留 13.38% retrospective cached OCR evaluation 的独立身份。按亥集和補遺分开报告，分析页面密度、小字比例、低频代理和框组复杂度的相关。

## 10. 版本学与排版还原应用

以第 312 页相邻框与跨栏续框、第 349 页生僻字构形说明、第 362 页“事”条校改为案例。说明排版还原如何帮助版本学。

- 校改文字可以附着在原刻格位，不挤移后文地址。
- 框组边界可以判断引书范围，避免把相邻题名误合并。
- 跨栏续框可以区别行款差异和引文边界差异。
- PUA 字形、构形描述和扫描裁片可以同时保存，便于新释读替换而不丢失原始见证。
- 与另一版本比较时，可以分别对读字符、格位、框线、圈注和页码，定位版本差异来自文字、版式或编辑层。

## 11. 获取、权利、局限与结论

分别说明扫描、标注和字体的权利状态。保留原书年代不能代替数字文件授权核验的表述。总结数据集对符合古籍阅读顺序 OCR、版式识别、排版还原、字体复刻和版本学对读的用途。列出独立复标、跨版本测试、训练规模消融和逐像素视觉重建作为后续工作。
