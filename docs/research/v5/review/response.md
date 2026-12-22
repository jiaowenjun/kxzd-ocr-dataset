# KXZD v5 逐条审稿回应

## 总体修订方向

感谢审稿人把 v4 的问题进一步收束到证据强度和实验解释。v5 将论文主线改为“逻辑组成先行、物理校准随后、文本与版式分层评价”。标题继续使用 Page-Linked Dataset。论文不再把占用格 F1、缓存 OCR CER 或字体 Dice 合并成单一的页面复原分数。

## P0 事项

### 1. Occupied Slot F1 解释过强

**回应。** 已将重建统一为四个对象层次。Image alignment 评价版框和字符的像素位置。Editable composition 评价格位、读序、空格、圈和框组。Text reconstruction 评价字符身份与格位联合正确。Visual reconstruction 讨论字体、版框和标记的外观复原。摘要和结果表同时报告 logical slot F1 约 0.934、pixel-box F1 约 0.102、joint text-and-slot F1 约 0.386--0.390，不再把 0.934 称为页面重建质量。

新增 `stage-decomposition.json` 和图示说明同一字符的 logical position、reference pixel box 与 predicted pixel box。讨论中明确候选格位本身提供了强规则先验，逻辑分数高不等于物理定位准确。

### 2. 13.38% CER 不是严格 held-out benchmark

**回应。** 13.38% 现称 `retrospective cached OCR evaluation`。摘要弱化这一数字，并明确缓存可能参与过制稿，模型是否见过测试页面无法排除。它与当前 scan-based CNN reconstruction 是两条实验链路。53 页拒识继续保留，给定版心的 56.96% 继续单列，不能由两条链路的差值推断版式识别的因果影响。

### 3. 人工审核、坐标验证和 ground truth 的边界

**回应。** 新增作者说明和质量章节。机器生成的版框和字格先由审核人评估，文字、结构、版框和字格均通过后才标记初校。后续 `.gj` 提交和版框、字格修复提交记录进一步的人工审核。论文分开使用 `machine-proposed`、`human-reviewed`、`human-corrected` 和 `human-verified`。411 页四边人工核验版框是独立几何证据。6,413 页其余版框没有独立人工几何复测。119 页复核方案仍是计划，v5 不虚构二次盲标错误率。

## P1 事项

### 4. 数据划分与泛化

**回应。** 明确称为同一武英殿底本内的 collection-level generalization，不称跨版本泛化。5,421 页是可用训练集合，图像 CNN 运行使用固定 400 页训练 panel、48 页验证和每个测试集合 80 页。v5 将这两个规模分开报告，并把训练样本规模消融列为下一次实验。新增 160 页的密度、小字比例、低频代理和框组复杂度相关分析。低频代理使用冻结的 top-1,024 训练词表外比例，相关系数只作探索性说明。

### 5. 字体 Dice

**回应。** 指标改称 `foreground-shape similarity`。v5 新增每格配对差值、差值中位数、按页 bootstrap 区间、Wilcoxon signed-rank 和符号检验。1,421 对字格的平均差值为 0.0971，配对差值中位数为 0.0877，页均值 bootstrap 95% CI 为 [0.0909, 0.1033]。仍明确说明 Otsu、裁切、缩放、墨迹粗细和同源扫描会影响结果。正式图只使用数据集内对应字符。

### 6. 三层重建统一

**回应。** 新增统一任务表，并在 benchmark protocol 中给出监督和指标。当前基线本身已经先做版框定位和网格校准，再做逻辑解码。v5 将其作为两阶段诊断基线，而不是新方法贡献。未来模型应分别优化逻辑排版和物理几何。

## P2 与专业建议

- 规则网格与真实物理几何分开称为 `ideal grid position` 和 `observed glyph position`。
- `character identity`、`glyph variant` 和 `printed occurrence` 分开定义。
- `book-title-box` 只表示视觉关系，不直接断言文献学实体。
- 新增 `Page-linked Evidence Model`，把原始见证、文字层、版式层、编辑层和可追溯数字版本分开。
- 第 312、349、362 页案例标题改为 `Page-linked evidence for textual criticism`，并强调原页对读和排版还原的用途。
- 6,824 与 6,823 的关系明确为全库页目与通过初校页数，唯一草稿是第 26 页。
- 760 候选格位的完整组成写入 `candidate-breakdown.json`。
- 两个 seed 只称 two independent runs，不称充分稳定性证明。
- bootstrap 区间明确只反映页级抽样，不覆盖 seed、训练规模和数据划分变化。
- 版权和扫描、字体、标注的权利状态继续分别保留未核验说明。

## 尚未完成事项

独立互盲复标、119 页真实二次审核、训练规模消融、跨版本测试和逐像素视觉重建仍需要新的数据或实验。v5 将这些列为限制和后续工作，不以现有提交历史替代独立误差率。
