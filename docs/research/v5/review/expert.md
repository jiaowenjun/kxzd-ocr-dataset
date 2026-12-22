# **KXZD-v4 论文深度审稿报告**

**审稿对象：** *KXZD: A Page-Linked Dataset for Reconstructing the Wuyingdian Kangxi Dictionary*

**审稿版本：** KXZD-v4（11 页）

**审稿方式：** 重新独立审阅，并与上一版 KXZD-v3 逐项比较。

**综合审稿结论**

显著进步

# **Major Revision**

仍建议大修，但已从贡献定位和数据描述不充分，转向实验有效性与证据强度的进一步完善。

| 评价维度   | v3     | v4          |
| ------ | ------ | ----------- |
| 研究定位   | 较模糊    | 明显清晰        |
| 核心概念定义 | 不够严格   | 已形式化        |
| 标注体系   | 描述性    | 增加关系与基数约束   |
| 标注质量   | 主要披露状态 | 增加审核流程和质量证据 |
| 数据统计   | 基础统计   | 明显完善        |
| OCR 实验 | 无      | 增加          |
| 页面重建实验 | 无      | 增加          |
| 泛化能力分析 | 无      | 增加跨集合测试     |
| 局限性讨论  | 较简单    | 更加诚实具体      |

## **一、总体评价：v4 是一次实质性进步，而不是简单的文字润色**

我先给出一个明确判断：

**v4 已经基本解决了上一版最重要的学术定位问题，并且通过增加标注审核、重建实验和 OCR 评价，使论文从单纯的数据集介绍转变为具有初步实验验证的数据集研究。**

我认为，这一变化非常重要。

上一版（v3）的核心论证是：

> 我们构建了一个能够将古籍字符、位置、版面结构和特殊标记关联起来的数据集。

而 v4 进一步尝试证明：

> 这种关联不仅存在于数据结构中，而且能够支持文本转录、版面重建、字符定位和文献校勘等实际任务。

这使得论文的学术贡献更加完整。

尤其值得肯定的是，作者没有简单地增加一个 OCR 模型实验来装饰论文，而是开始区分三个不同层次：

1. Image Alignment：图像与标注之间的空间对应。
2. Editable Composition：结构化文本与可编辑排版之间的对应。
3. Visual Reconstruction：从扫描图像恢复具有视觉空间属性的页面。

这个区分是 v4 最重要的概念性进步。

不过，经过仔细审阅，我发现 v4 也引入了一些新的问题。其中有些是实验设计上的问题，有些则是论文的核心主张与实验结果之间尚未完全建立逻辑联系。

**目前最需要警惕的不是实验结果不够好，而是部分实验结果的含义可能被读者理解得比它们实际能够证明的更强。**

下面详细分析。

# **二、v3 到 v4 的关键改进及其学术价值**

## **2.1 论文标题和研究定位：改进非常正确**

改进显著

v3 标题：

\* A Dataset for One-to-One Reconstruction of the Wuyingdian Kangxi Dictionary\*

v4 标题：

\* A Page-Linked Dataset for Reconstructing the Wuyingdian Kangxi Dictionary\*

我赞同这一修改。

上一版使用 One-to-One Reconstruction，容易让读者认为论文所提供的是一种完整、严格的一对一重建方法。

实际上，作者提供的是数据集，而不是一个完整的重建算法。

v4 将标题调整为 Page-Linked Dataset，准确表达了数据集最有特色的设计：

**以原始页面为中心，将字符、单元格、版面结构和文本顺序建立可追溯的关联。**

同时，v4 没有完全放弃 One-to-One，而是在第 1 页将其限定为：

> a bijection between occupied cells and recorded occurrences.

这个处理是正确的。

现在的逻辑是：

- 一个 occupied cell 对应一个 recorded occurrence；
- 一个 recorded occurrence 对应一个 occupied cell；
- 一个 occurrence 可以对应一个或多个 Unicode scalar values。

因此，字符单元格与 Unicode scalar 不再被错误地视为一对一关系。

这是一个实质性的概念改进。

### **但仍建议进一步完善**

v4 第 3 页定义：

\\[ C\setminus B \leftrightarrow G \\]

其中：

- \\(C\\)：记录的所有单元格；
- \\(B\\)：显式空白单元格；
- \\(G\\)：印刷字符实例。

这个定义在数学上是合理的，但还缺少两个细节：

**第一，空白单元格与未记录区域必须严格区分。**

作者已经说明：

> Unrecorded areas need not be blanks.

这是正确的。

但建议进一步说明，空白单元格究竟是：

- 网格中实际保留的空白位置；
- 原文中存在的缺字或缺损位置；
- 排版上预留的间隔；
- 其他特殊空白。

这几种情况在古籍排版和 OCR 中可能具有完全不同的含义。

**第二，occurrence 的语义需要进一步明确。**

建议统一使用 Printed Occurrence 或 Glyph Occurrence，而不要在不同章节中混用 Cell、Glyph、Occurrence。

因为：

- Cell 是排版位置；
- Glyph 是具体字形实例；
- Occurrence 是文本中的一次字符出现。

三者在理论上并不是完全相同的概念。

如果一个单元格内存在叠置字形或合体字，Occurrence 究竟对应整个印刷对象，还是其中的字符成分，需要有明确规定。

总体而言，这部分已经从上一版的概念性描述提升为具有形式化约束的模型定义。

## **2.2 引言：研究问题的提出更加有说服力**

改进显著

v4 第 1 页开头的案例：

> A corrected quotation can be easy to search yet difficult to locate on the printed page.

这是一个很好的切入点。

它不再泛泛地强调古籍 OCR 的困难，而是直接提出一个具体的文献学问题：

搜索系统可以找到被校正后的引文，但研究者仍然需要找到原始印刷页面，确定校改前的文字、书名边界和字符位置。

这实际上将古籍 OCR 与数字文献校勘联系了起来。

更重要的是，v4 引言中的例子与第 9 页的具体实验案例相互呼应：

- 第 362 页：保留原始八个字符，并将后续六字校改与其关联。
- 第 312 页：区分相邻的两个书名框，并识别跨列延续的书名。

这种首尾呼应使论文形成了较完整的论证链条。

我认为这是 v4 在论文叙事方面最大的提升。

### **一个进一步的建议**

目前引言仍然偏重具体案例，建议增加一句更具概括性的研究问题：

> How can an OCR dataset preserve the relationship between what a historical document says, where it is printed, and how its typographic structure organizes the text?

这能够将案例提升为一般性的研究问题。

同时建议明确指出，KXZD 研究的是 Historical Printed Document Reconstruction，而不只是 Ancient Chinese OCR。

因为它的主要创新已经超出了传统 OCR 的字符识别范畴。

## **2.3 标注质量章节：这是 v4 最重要的改进之一**

改进显著

v3 将数据质量、数据可用性和局限性放在第 6 节，主要披露：

- 6,824 页的几何标注均为机器提议；
- 411 页版框为人工来源；
- 6,413 页版框为机器提议；
- 折口区域未审核。

v4 将其独立为第 4 节：

**Human Review and Evidence of Quality**

这是正确的调整。

尤其是增加了以下内容：

1. 两个人员参与标注和审核；
2. 6,823 页通过第二人的审核；
3. 1 页仍处于草稿状态；
4. 通过 Git 历史记录展示标注修正；
5. 对 411 页人工验证版框进行量化比较；
6. 提供 119 页分层抽样数据和仲裁协议。

这些改进使得论文不再只是披露标注的来源，而是开始讨论标注的可信程度。

### **我特别肯定一个细节**

v4 第 4 页明确写道：

> This procedure does not yield two independent transcripts from which to estimate inter-annotator agreement.

这句话非常重要。

作者没有将第二人的审核直接包装成双人独立标注，也没有使用并不存在的标注一致性数据。

这是比较严谨的学术态度。

但是，这一节仍然存在一个重要问题，后面会详细讨论：

**审核通过、坐标人工验证和 Ground Truth 准确性，仍然是三个不同概念。**

目前作者对这三个概念的边界虽然比 v3 清楚，但尚未完全建立。

## **2.4 数据统计：从简单的规模描述提升为数据分布分析**

改进显著

v4 第 5 页是另一个进步明显的部分。

上一版主要介绍：

- 字符数量；
- 单元格数量；
- 书名框数量；
- 圈点数量；
- Unicode 覆盖率。

v4 增加了：

- 每种标注对象出现的页面数量；
- 跨列书名组数量；
- 双片段及三片段书名组数量；
- 多 scalar 单元格数量；
- 每页字符数量分布；
- 单字符低频分布；
- 高频字符的 Token 占比。

例如：

- 18,157 种字符只出现一次；
- 出现超过 10 次的 7,860 种字符，共贡献 2,145,131 次出现。

这组数据很有价值。

它揭示了 KXZD 的字符分布存在明显的长尾特征。

这对于 OCR 研究具有直接意义：

**数据集具有较高的字符类型覆盖率，并不意味着模型能够同样有效地识别这些字符。**

尤其是《康熙字典》中的罕见字，很多可能只出现一次，而大量常见解释文字会重复出现。

这会导致训练过程受到高频字符的主导。

我建议保留这一部分，并进一步深化。

## **2.5 实验章节：论文从数据集描述走向实证研究**

重大进步

v3 没有任何模型实验。

v4 新增第 7 节：

**Page Reconstruction and Textual Criticism**

这一节包含：

- 数据集划分；
- 参考重建；
- 基于扫描图像的重建；
- OCR 结果；
- 阅读顺序评价；
- 字符定位评价；
- 书名框分组评价；
- 圈点评价；
- 跨集合性能比较。

我认为这是必要且正确的方向。

尤其值得肯定的是，作者没有将 CER 作为唯一评价指标。

例如，v4 报告了：

| 评价任务                   | 主要结果   |
| ---------------------- | ------ |
| Occupied Slot F1       | 0.934  |
| Pixel Detection F1     | 0.102  |
| Large Type F1          | 0.765  |
| Explicit Blank F1      | 0.313  |
| Circle F1              | 0.783  |
| Frame Boundary F1      | 0.534  |
| Exact Group F1         | 0.370  |
| Kendall's τ            | 0.995  |
| Joint Text and Slot F1 | 0.390  |
| Body CER               | 13.38% |

这些指标共同揭示了一个很有价值的现象：

**模型可能已经能够较好地判断字符应该处于哪个逻辑位置，但仍然无法准确恢复字符在原始扫描图像中的物理位置。**

这恰好对应古籍页面重建的两个不同难点：

- 排版结构恢复；
- 物理空间恢复。

这是 v4 最值得深入讨论的实验发现。

不过，下面我会指出，这组结果也暴露了当前实验设计中最值得修改的地方。

# **三、v4 仍然存在的核心问题**

下面是本次审稿最重要的部分。

我将其分为六个主要问题，其中前三个直接关系到论文实验结论的可信度。

## **3.1 最重要的问题：0.934 的 Occupied Slot F1 并不能代表页面重建质量**

重大问题 1

这是我审阅 v4 后最想提醒作者的地方。

v4 摘要强调：

> On a 160-page subset, two scan-based reconstruction runs reach about 0.934 F1 for occupied grid slots.

这个数字看起来非常好。

但第 7–8 页的其他指标告诉我们，实际情况复杂得多：

- Occupied Slot F1：0.934；
- Pixel Detection F1：0.102；
- Centre Error：0.510；
- Joint Text and Slot F1：0.386–0.390。

这说明模型的逻辑位置预测和真实空间定位之间存在巨大差异。

### **为什么会出现这种现象？**

论文描述的模型不是直接在完整页面上预测所有字符的边界框。

它首先利用图像投影估计页面范围和网格位置，然后生成候选槽位：

- 八个文字列；
- 每列 24 个小字行位置；
- 其他大字、居中字等候选位置；
- 合计 760 个候选槽位。

模型主要学习判断：

- 某个槽位是否存在字符；
- 属于什么类型；
- 是否为书名框起始或延续；
- 是否为圈点字符；
- 是否属于已知文本类别。

这种方法本身没有问题。

但需要注意：

**候选槽位的存在，已经向模型提供了相当强的先验空间结构。**

模型预测正确的逻辑槽位，不等于准确检测了原始图像中的字符位置。

例如：

一个字符可能被模型正确分配到第 4 列第 12 个位置，但其预测边界框向左偏移 57 像素。

在逻辑位置评价中，这个结果可能完全正确。

在 IoU 评价中，却可能被判定为错误。

这正是为什么 Occupied Slot F1 能达到 0.934，而 Pixel Detection F1 只有 0.102。

### **这里存在一个论文表达风险**

如果摘要只强调 0.934，读者可能误以为模型已经具备很强的页面重建能力。

但实际上：

\\[ \text{Logical Slot Accuracy} \neq \text{Pixel-level Reconstruction Accuracy} \\]

建议作者明确将结果分成三个层次：

| 层次   | 任务             | 当前结果     |
| ---- | -------------- | -------- |
| 逻辑结构 | 判断字符是否位于正确网格位置 | F1 0.934 |
| 空间定位 | 判断字符是否位于正确图像区域 | F1 0.102 |
| 联合重建 | 同时满足文字和位置正确    | F1 0.390 |

我甚至建议在论文中增加一张专门的图，展示同一个字符：

- 参考逻辑位置；
- 模型预测逻辑位置；
- 参考图像边界框；
- 模型预测图像边界框。

这样可以直观解释逻辑位置与物理位置之间的区别。

### **更深层的研究问题**

我认为这里实际上揭示了一个比当前实验更重要的问题：

**规则性古籍版式中，OCR 模型是否应该将版面结构识别和字符定位作为两个独立任务？**

《康熙字典》具有相对规则的文字列和网格结构。

因此，可以先恢复逻辑排版，再恢复字符的实际物理位置。

这种两阶段方法可能比直接端到端检测更加有效。

建议作者在 Discussion 中明确讨论这一点。

## **3.2 OCR 的 13.38% CER：目前不足以作为严格的 Held-out Benchmark**

重大问题 2

这是 v4 中最需要谨慎处理的另一个问题。

摘要报告：

> Cached body predictions yield a character error rate of 13.38% over 800 held-out pages.

第 8 页进一步解释：

- 使用缓存的 guji-ocr line crops；
- 使用 Paddle ONNX predictions；
- 根据 page number、scan digest 和 algorithm signature 匹配结果；
- 无法排除这些预测在之前已经接触过相应页面；
- 53 页因缺少连贯的小字序列被拒绝；
- 对这 53 页将预测记为空，因此计入全部 853 个参考字符的错误。

这里有两个层次的问题。

### **问题 A：Held-out 与 Prior Exposure 之间存在逻辑张力**

作者虽然通过扫描图像哈希确保训练集和测试集没有完全重复的图像，但又明确表示：

> we cannot rule out prior exposure.

这意味着：

这些缓存预测可能来自此前已经训练过、调试过或针对相关页面进行过优化的模型。

那么，800 页虽然没有出现在当前划分的训练集中，但不能完全保证它们对于缓存模型而言是未见数据。

这里必须区分：

- Dataset split isolation；
- Model training isolation；
- Development-time exposure；
- Test-set independence。

当前论文只充分说明了第一点。

因此，13.38% 不能无条件被称为严格的 Held-out OCR Benchmark 结果。

### **问题 B：缓存结果与当前模型实验不是同一条实验链路**

v4 第 7 页的 scan-based reconstruction 使用：

- 自己的候选槽位；
- 自己的 CNN；
- 自己的字符词表；
- 自己的预测结果。

第 8 页的 13.38% CER 则来自已有 OCR 系统的缓存结果。

这两类结果的模型、数据处理和实验目的都不同。

它们可以同时出现在一篇数据集论文中，但必须明确区分：

1. Dataset-specific reconstruction baseline；
2. Retrospective OCR evaluation；
3. Independent held-out benchmark。

我建议将 13.38% 明确定位为 Retrospective OCR Evaluation，而不是作为当前数据集提供的正式基准成绩。

### **我的具体建议**

最佳方案是：

- 使用明确固定的 OCR 模型；
- 公开模型权重和版本；
- 固定预处理参数；
- 确保测试页面没有参与模型训练或调参；
- 直接在 800 页测试集上运行；
- 保留所有页面，包括模型失败页面；
- 提供按页面统计的 CER。

如果无法重新运行，则建议在摘要中弱化这项结果，并在正文中明确说明它属于历史缓存预测的回顾性评价。

这并不会削弱论文，反而会提升实验的可信度。

## **3.3 标注审核与 Ground Truth 的关系仍然不够清晰**

重大问题 3

v4 第 4 页称：

> A second person approved 6,823 pages after reviewing the annotation and the proposed frame and grid.

但紧接着又说明：

- 所有 6,824 页的 Cell 坐标仍然带有 `machine_proposal` 状态；
- 只有 411 页具有人工验证的四条版框边缘；
- 其余 6,413 页的 Frame 仍然是机器提议；
- 所有 Fold Region 都没有独立验证。

这里出现了一个容易引起误解的地方。

如果第二个人审核了 Proposed Frame and Grid，为什么 Cell Coordinates 仍然是 Machine Proposal？

这两者并不必然矛盾，但作者需要解释清楚。

我认为作者的真实工作流程可能是：

**自动生成初始标注**

Machine-proposed frame / grid / cells

**第一人完成标注**

文字、结构和页面关系

**第二人进行页面审核**

检查文字、布局和提议的网格

**通过审核并进入正式数据集**

但不等同于每个坐标都经过独立测量

如果这是实际流程，那么作者应该明确区分：

| 术语               | 实际含义         |
| ---------------- | ------------ |
| Machine-proposed | 坐标最初由算法生成    |
| Human-reviewed   | 人工检查整体结果     |
| Human-corrected  | 人工修改了相应标注    |
| Human-verified   | 人工独立确认其几何准确性 |

尤其要避免将 Human-reviewed 与 Human-verified 混用。

### **119 页分层抽样与仲裁协议是一个很好的补充，但还不够**

作者提到了 119 页分层抽样和 adjudication protocol。

但是，论文没有充分展示：

- 119 页分别来自哪些集合？
- 如何抽样？
- 审核了哪些标注层？
- 有多少字符被重新转录？
- 有多少边界框被修改？
- 有多少书名分组被修改？
- 最终有多少错误？
- 不同标注对象的错误率分别是多少？

建议增加一个 Annotation Quality Table。

例如：

| 标注对象            | 抽样数量 | 检查数量 | 错误数量 | 错误率 |
| --------------- | ---- | ---- | ---- | --- |
| Body text       | 待报告  | 待报告  | 待报告  | 待报告 |
| Cell assignment | 待报告  | 待报告  | 待报告  | 待报告 |
| Reading order   | 待报告  | 待报告  | 待报告  | 待报告 |
| Frame grouping  | 待报告  | 待报告  | 待报告  | 待报告 |
| Circle targets  | 待报告  | 待报告  | 待报告  | 待报告 |

这里不要求作者重新对 6,824 页全部人工标注。

但至少需要有一组独立、可复核的质量评价结果。

**我认为，这仍然是整篇论文最重要的质量保障缺口。**

## **3.4 实验数据划分存在一定的泛化能力解释风险**

重要问题 4

v4 第 7 页的划分方式：

| 数据集             | 页面数   | 用途         |
| --------------- | ----- | ---------- |
| 前 10 个集合（子集至酉集） | 5,421 | Training   |
| 戌集              | 602   | Validation |
| 亥集              | 473   | Test       |
| 补遗              | 327   | Test       |

实验进一步从训练集合中选择每个集合 40 页，共 400 页；验证集选择 48 页；两个测试集合各选择 80 页，共 160 页。

这种设计有一个明显优点：

**它不是简单随机划分，而是尝试以不同集合为单位测试模型的泛化能力。**

这比同一批页面随机拆分更有价值。

但是，仍有三个问题。

### **问题 A：测试的是跨集合泛化，不是跨版本泛化**

所有页面仍然来自武英殿本《康熙字典》。

虽然不同集合可能存在不同的文字密度和版式分布，但它们共享同一套刻印传统和基本排版体系。

因此，论文能够证明的主要是：

- 同一版本内部不同集合的泛化能力；
- 一定程度上的不同页面密度适应能力。

不能证明：

- 不同刻本之间的泛化能力；
- 不同字体风格之间的泛化能力；
- 不同古籍版式之间的泛化能力。

作者在第 10 页已经承认单一版本的限制，这是正确的。

我建议在第 7 页明确称为 Collection-level Generalization，而不是使用容易让人理解为跨版本泛化的表述。

### **问题 B：训练集规模与实际实验训练规模不一致**

论文写明训练集合有 5,421 页，但实际图像实验只从中抽取 400 页。

这个设计可以理解，可能是为了降低实验成本。

但应该明确：

**0.934 的 Occupied Slot F1 是基于 400 页训练样本获得的结果，而不是 5,421 页全部参与训练的结果。**

建议补充：

- 为什么选择每个集合 40 页？
- 400 页是否足以代表 5,421 页的分布？
- 是否尝试过更大的训练样本？
- 训练样本规模变化是否影响模型性能？

最好增加一个简单的训练数据规模消融实验：

建议增加的训练规模消融实验

以下是建议的实验分组，不代表论文已有结果。

01100200400800

这里不需要一定增加复杂实验，只要能够说明 400 页训练规模的选择依据即可。

### **问题 C：测试集合之间存在明显的分布差异**

论文报告：

- Hai：Joint Text and Slot F1 = 0.441；
- Supplement：Joint Text and Slot F1 = 0.299。

两者差异比较大。

同时，第 10 页的集合统计显示：

- Hai 的字符密度较高；
- 补遗的字符数量和页面数量比例不同；
- 补遗没有圈点标注；
- 补遗的大小字分布也与其他集合存在差异。

这说明模型性能差异可能来自多个因素：

1. 页面字符密度；
2. 字符类别分布；
3. 版式分布；
4. 特殊标记分布；
5. 字符频率分布。

作者已经写明不能确定性能差异的具体原因，这是正确的。

但建议进一步分析：

- CER 与页面字符密度的关系；
- Joint F1 与小字比例的关系；
- 不同集合的低频字符占比；
- 不同集合的书名框复杂程度。

否则，0.441 与 0.299 只能说明两个测试集合的结果不同，不能说明为什么不同。

## **3.5 字体质量评价仍然存在实验设计上的不足**

重要问题 5

v4 第 6 页新增了一项很有价值的实验。

作者选取了 160 页测试样本中的字符：

- 最多每页抽取 10 个；
- 仅选择无框线、单 scalar 小字；
- 限定在基本汉字区；
- 两种字体均能够映射；
- 使用 Otsu 二值化；
- 裁切前景并调整到 64 × 64。

然后比较扫描字符与两种字体的前景 Dice：

| 字体         | Mean Foreground Dice |
| ---------- | -------------------- |
| Base Song  | 0.253                |
| Wuyingdian | 0.350                |

这个实验的思路是正确的。

作者希望证明，武英殿字体相较于通用宋体，在视觉上更接近原始扫描字形。

这是一个有意义的贡献。

但我认为目前的证据还不足以支持更强的字体质量结论。

### **问题 A：Dice 指标可能受到几何预处理的影响**

字符经过：

- Otsu 二值化；
- 前景裁切；
- 64 × 64 缩放；

之后再计算 Dice。

这种方法会使评价结果受到以下因素影响：

- 字形粗细；
- 字符居中方式；
- 轮廓缩放；
- 字符内部留白；
- 扫描噪声；
- 字形结构差异。

特别是，古籍印刷字形往往存在墨迹扩散和刻版磨损。

因此，Dice 更准确地说是前景形状相似性指标，而不是字体质量指标。

### **问题 B：存在字体构建与测试样本之间的数据来源重叠风险**

作者在第 6 页主动承认：

> Font construction may draw on the same scans.

这是非常重要的限制。

如果字体的部分字形就是根据这些扫描页面描摹或构建的，那么在同一批页面上进行字体相似性评价，可能高估字体的泛化表现。

这并不意味着当前实验无效。

但必须区分：

- In-sample glyph reconstruction；
- Held-out glyph reconstruction；
- Independent visual comparison。

### **问题 C：缺少统计显著性和配对比较**

作者目前只报告平均 Dice。

但同一字符的 Base Song 和 Wuyingdian 两种字体是配对比较。

建议增加：

- 每个字符的 Dice 差值；
- 中位数差值；
- Bootstrap 置信区间；
- 配对统计检验；
- 不同字符结构类别的结果。

另外，建议增加一组视觉对比：

**建议增加的字体评价展示**

[NO.1 宋体的角是什么角？（上） - TYPE-chan - Medium](https://images.openai.com/static-rsc-4/EQVhq9d_6eI9XB_mb7VVWyV-S3qxT6ciEGL9PY-bSMabm2-HQJhoiGudmkXT14mq2bfBTTh6wFgD-WhLw5I7I48dWNqP11ve5gSxCb5JXYC1prRwTYOKIHJ3HJitla0TJxtuEM5KpoHRPQ5jcc63C_gXcRI8KrCpT1SvPZyX6-I?purpose=inline)

Base Song

[1. 康煕字典｜東京都立図書館](https://images.openai.com/static-rsc-4/HGwl2LJyfSXlArvmI3lnu9LugtxyXjrRXwTrTb8eFcjPyyspIxTj2ShXATvgE6tj2VK-QIVMHFJmt6Qg2c8bLdwT3iVTMJkwNqgH4dTZQ0J2pKdkFWNgiLR55nxcWJbdj0P6R4driszvqIA7MbJgeMaVqmD-IXcALFFNZJVyqek?purpose=inline)

Original Scan

[画数が一番多い漢字『康煕字典』（記事52）｜さのま（中国から）](https://images.openai.com/static-rsc-4/xllp8PH--nlQQ0demblMi60LH4ugH6qkEhqbhdFN2FyuGAdHIHKidkm21mmIADBql9GhgADkyR6py7XRSD8X8vOcGl4LD4NISwm1uU45CTf5PEoDZMLLurfZU-Lq3i5I7dQCWKp9zZuCZp37nU0LLwLP4-focRnPlAOM0zfh62Q?purpose=inline)

Wuyingdian Font

示意性的展示结构。正式论文应使用数据集中完全对应的字符样本，而非这些示意图片。

特别建议挑选：

- 横画、竖画较多的字；
- 多组件结构字；
- 左右结构字；
- 上下结构字；
- 罕见异体字。

这样能够更好地说明字体重建究竟改善了什么。

## **3.6 论文对 Reconstruction 的三个层次仍然需要进一步统一**

重要问题 6

v4 第 3 页提出三个目标：

1. Image Alignment；
2. Editable Composition；
3. Visual Reconstruction。

这是正确的，但后文实验并没有完全按照这三个层次组织。

例如：

- Reference Reconstruction：主要验证序列化和反序列化；
- Scan-based Reconstruction：主要验证网格槽位和字符分类；
- Cached OCR：主要验证文本识别；
- Font Comparison：主要验证字体形状相似度。

这些实验分别对应不同能力。

建议在论文中建立一个统一的任务—数据—指标关系表：

| Reconstruction 层次     | 核心问题      | 数据集提供的监督               | 评价指标                   |
| --------------------- | --------- | ---------------------- | ---------------------- |
| Image Alignment       | 字符在哪里？    | Pixel Bounding Boxes   | IoU、Centre Error       |
| Editable Composition  | 字符如何组织？   | Cell、Grid、Order、Marks  | Slot F1、Order、Group F1 |
| Text Reconstruction   | 印刷了什么？    | Unicode、PUA、Text Spans | CER、Character Accuracy |
| Visual Reconstruction | 如何恢复视觉页面？ | 字体、网格、边框、特殊标记          | 结构保真度、视觉相似度            |

我认为，这张表可以成为全文的核心方法论框架。

目前论文已经有足够的材料构建它，只是还没有完全将这些材料组织到同一逻辑体系下。

# **四、从中文古籍 OCR 专业角度，我认为还有三个容易被忽略的问题**

这一部分是我认为可以进一步提升论文专业深度的地方。

## **4.1 规则网格不等于真实古籍排版几何**

这是一个比较深层的问题。

论文的 Scan-based Reconstruction 使用：

- 水平投影；
- 九条等间距垂直线；
- 八个文字列；
- 每列 24 个小字行位置。

这是一种合理的网格建模方式。

但古籍实际印刷页面并不一定严格遵循等距网格。

尤其是：

- 大字；
- 双行小字；
- 夹注；
- 居中小字；
- 跨行书名；
- 圈点；
- 抬头；
- 避讳和缺笔；
- 版心与边框附近的特殊文字。

这些情况可能导致字符中心偏离理想网格。

而且，木刻印刷本身也可能存在：

- 刻版误差；
- 版面倾斜；
- 印刷变形；
- 纸张伸缩；
- 扫描透视畸变。

因此，建议作者明确区分：

\\[ \text{Ideal Grid Position} \\]

与

\\[ \text{Observed Glyph Position} \\]

前者描述排版系统的逻辑位置，后者描述实际印刷字形在扫描图像中的位置。

我认为这恰好可以解释当前实验中的一个重要现象：

逻辑槽位预测很高，但像素定位效果较差。

**建议作者将这种差异从实验局限提升为研究发现。**

## **4.2 字符身份、字形和印刷实例之间仍有进一步研究空间**

v4 第 6 页对 PUA 字符的处理比 v3 更加严谨。

特别是作者承认：

> The number demonstrably absent from Unicode remains unknown.

这句话值得肯定。

它避免了将所有无法直接识别的历史字形都视为 Unicode 未收录字符。

但目前仍然可以进一步区分：

| 层次                 | 示例        | 应记录的信息        |
| ------------------ | --------- | ------------- |
| Character Identity | 某个确定的汉字   | Unicode 或考释身份 |
| Glyph Variant      | 同一字符的历史异体 | 字形关系、IDS、字形说明 |
| Printed Instance   | 某页面上的具体字形 | 页面、单元格、裁切图    |

例如，一个字形可能：

- 有明确 Unicode 身份；
- 但与现代字体中的字形差异较大；
- 需要专门字体才能正确显示；
- 在原始扫描中又存在刻版或印刷变形。

如果将这些问题全部通过 PUA 解决，长期来看会造成字符身份与字形身份的混淆。

建议作者在未来版本的 PUA Registry 中明确区分：

1. 未确定字符身份；
2. 已知字符的未编码异体；
3. 已知字符的特殊印刷字形；
4. 尚待考证的疑难字形。

这对于未来扩展到其他古籍版本非常重要。

## **4.3 书名框是视觉关系，不应过早等同于文献学实体**

我非常认可 v4 第 3 页这段话：

> The field name “book-title box” describes a visible convention. A group may include a chapter or section name. Identifying a bibliographical work requires interpretation.

这是一种很成熟的处理方式。

因为古籍中框线内的文字并不一定都是书名，也可能是篇名、章节名、文献出处或其他特殊排版文字。

如果数据集直接把所有框内文字都标记为 Book Title，就会将视觉结构与文献语义混为一谈。

作者目前已经意识到这个问题。

我建议进一步强化：

- Frame Group：视觉分组；
- Text Group：字符序列分组；
- Bibliographic Entity：文献实体。

三者应该分别建模。

例如：

```
Frame Group
    ├── Text Fragment A
    ├── Text Fragment B
    └── Text Fragment C

Bibliographic Interpretation
    ├── Type: Book / Chapter / Section / Citation
    ├── Candidate Identity
    └── Confidence / Evidence
```

目前 KXZD 只需要可靠地提供 Frame Group，不必强行完成文献实体识别。

这既能降低标注主观性，又能使数据集更适合后续数字人文研究。

# **五、v4 值得肯定的其他学术优点**

前面讨论了较多问题，但我不希望审稿意见给人一种论文仍然存在大量基础缺陷的印象。

事实上，v4 已经有几个方面做得相当不错，应该保留，而不是在修改中反复推倒重来。

## **5.1 第 9 页的文献校勘案例，是全文最有学术价值的部分**

核心亮点

我认为第 9 页是全文最值得保留和进一步强化的章节。

作者选取了三个案例。

**案例一：第 312 页的相邻书名框。**

- 唐韻与韻會相邻，但属于两个不同的框组；
- 史記儒林傳跨越两列，但属于同一个框组。

这个例子证明：

文字序列的连续性不能直接决定文献分组关系。

**案例二：第 362 页的校改。**

原始印刷文字保留：

```
三事正德利用後生
```

后世在线版本提供校改：

```
六府三事允治
```

两者不是简单的字符替换关系。

原文有八个字符，校改文本有六个字符。

如果直接将原文替换为校改文本，后续所有字符的位置都可能发生变化。

而 KXZD 的处理方式是：

- 保留原始八个印刷单元格；
- 保留原始阅读顺序；
- 将校改文字作为外部关联信息；
- 不破坏原始页面的空间位置。

这是一个非常好的设计。

它体现了数字古籍编辑中的一个重要原则：

**数字化校勘不能以修改原始文献证据为代价。**

原始文本、校勘文本和校勘关系应当是三个独立但相互关联的对象。

**案例三：第 349 页的疑难字。**

作者没有直接把 U+E701 替换为现代字符，也没有将后世在线版本的 IDS 描述直接拆成多个字符放进原始页面。

而是保留：

- 原始印刷单元格；
- PUA 编码；
- 字形裁切；
- 可搜索的描述性别名；
- 对应字体。

这个案例说明，字符身份尚未完全确定时，仍然可以建立可靠的视觉和文本关联。

### **我的建议**

这三个案例不应仅被当作数据集的展示样例。

它们实际上体现了三种不同的文献学问题：

| 案例   | 核心问题    | KXZD 提供的能力   |
| ---- | ------- | ------------ |
| 书名边界 | 文献结构识别  | 视觉分组与跨列关联    |
| 校改文本 | 版本与文本差异 | 原始文字与校改文字并存  |
| 疑难字  | 字符身份不确定 | 原始字形与描述性文本关联 |

建议作者将这一节的标题从单纯的 *Textual Criticism* 进一步明确为 *Page-linked Evidence for Textual Criticism*。

这样能够强调：KXZD 提供的是校勘所需的原始证据定位能力，而不是自动完成文献校勘。

## **5.2 对实验失败结果的披露非常诚实**

我特别肯定 v4 没有隐藏不理想的实验结果。

例如：

- Pixel Detection F1 只有 0.102；
- Explicit Blank F1 只有约 0.31；
- Exact Group F1 只有约 0.36；
- Fold OCR CER 达到 56.96%；
- 补遗集合的联合指标明显低于亥集。

这些结果并不好看。

但作者没有回避，反而专门解释了为什么逻辑位置预测和像素定位会产生差异。

这比只展示一个 0.934 的高分更有学术价值。

尤其是 Fold OCR：

72 个非空折口文本样本，356 次编辑，参考文本 625 个字符，CER 为 56.96%。

这说明折口 OCR 仍然是一个明显困难的问题。

作者将其作为独立通道进行测试，而不是混入正文 CER，这是正确的。

我建议保留这些结果，不要为了让论文看起来更漂亮而删去失败指标。

## **5.3 对版权、版本和长期保存的态度比较成熟**

v4 第 10 页专门讨论：

- 数据版本固定；
- 数据来源；
- 扫描图像许可；
- 字体许可；
- 转录文本许可；
- 长期保存；
- 独立复核；
- 跨版本泛化。

尤其是作者明确指出：

> The age of the book alone cannot settle rights in digital files.

这是正确的。

古籍原作进入公有领域，并不意味着现代扫描图像、数字化字体和第三方整理文本也自动进入公有领域。

建议继续保留这一部分。

不过，正式发表前仍需要尽可能提供实际许可信息，而不能长期只停留在 Rights Unverified。

# **六、v4 中需要立即核查的统计与实验细节**

这一部分是较具体的审稿检查清单。

有些问题不一定是错误，但目前容易造成读者理解困难。

| 位置     | 问题                         | 建议                |
| ------ | -------------------------- | ----------------- |
| 第 1 页  | 6,824 页与 6,823 页的关系        | 明确 Page 26 是唯一草稿  |
| 第 2 页  | 与其他数据集的比较仍较粗略              | 增加标注粒度和评价任务比较     |
| 第 3 页  | Cell、Occurrence、Glyph 概念边界 | 统一术语              |
| 第 4 页  | 人工审核与坐标验证的关系               | 明确审核范围            |
| 第 4 页  | 119 页抽样质量评估                | 公布抽样及审核结果         |
| 第 5 页  | 字符和单元格统计                   | 提供可复现统计脚本         |
| 第 6 页  | 字体映射数量                     | 解释不同统计集合的分母       |
| 第 6 页  | 字体 Dice                    | 增加配对置信区间          |
| 第 7 页  | 760 个候选槽位                  | 给出完整生成规则          |
| 第 7 页  | 400 页训练数据                  | 明确与 5,421 页的区别    |
| 第 7 页  | 两个随机种子                     | 避免将两次运行视为充分的稳定性证明 |
| 第 8 页  | 缓存 OCR 的 13.38% CER        | 明确其非独立模型测试性质      |
| 第 8 页  | 53 页失败样本                   | 进一步报告失败原因和分布      |
| 第 9 页  | 校改案例                       | 明确在线版本与原始版本的引用关系  |
| 第 10 页 | 权利状态                       | 尽可能补齐许可信息         |

## **6.1 一个值得注意的摘要问题：13.38% 与 63.25% 同时存在**

这是我认为作者必须认真处理的地方。

第 7 页的 Scan-based Reconstruction 模型：

- Seed 17：Body CER = 63.25%；
- Seed 29：Body CER = 63.16%。

而第 8 页的缓存 OCR 结果：

\- 800 页：CER = 13.38%。

这两个结果差距非常大。

但它们并不是同一个模型、同一种处理流程，也不是完全相同的评价任务。

如果摘要只报告 13.38%，读者可能会误认为这是论文提出的页面重建系统的 OCR 成绩。

这是不准确的。

建议摘要明确区分：

- Cached OCR evaluation：13.38% CER；
- Proposed scan-based reconstruction baseline：约 0.39 Joint Text-and-Slot F1。

甚至可以考虑不在摘要中报告缓存 OCR 的 13.38%，而将其放在正文作为补充性实验。

我更倾向于后者。

因为论文的核心贡献是数据集和结构化重建，而不是比较已有 OCR 系统的识别率。

**摘要应优先报告能够直接证明论文核心贡献的结果，而不是选择数值最好看的结果。**

## **6.2 760 个候选槽位的生成逻辑不够清楚**

论文第 7 页：

> Eight columns with 24 small rows yield 760 candidate slots.

这里需要进一步解释。

单纯的八列乘以 24 行只能得到：

\\[ 8\times24=192 \\]

显然 760 个候选槽位还包括了其他类型的候选位置。

建议作者明确给出：

- 双行小字候选槽位数量；
- 居中小字候选槽位数量；
- 大字候选槽位数量；
- 其他特殊类型候选槽位数量；
- 各类候选位置是否存在重叠。

这不仅是复现问题，还关系到模型评价的公平性。

因为候选槽位生成规则越准确，模型越容易获得较高的 Logical Slot F1。

## **6.3 两个 Seed 的实验不足以充分证明模型稳定性**

v4 使用 Seed 17 和 Seed 29。

两次实验结果比较接近：

| 指标                     | Seed 17 | Seed 29 |
| ---------------------- | ------- | ------- |
| Occupied Slot F1       | 0.934   | 0.934   |
| Joint Text and Slot F1 | 0.390   | 0.386   |
| Frame Boundary F1      | 0.534   | 0.527   |
| Circle F1              | 0.783   | 0.742   |

这说明两个运行结果在部分指标上比较稳定。

但对于数据集论文，我认为没有必要过度强调随机种子的稳定性。

更重要的是证明：

- 数据划分正确；
- 评价代码正确；
- 测试标签没有泄漏；
- 标注本身可靠。

因此，两次实验可以保留，但建议明确称为 two independent runs，而不要据此声称模型具有充分的鲁棒性。

另外，论文报告的 Bootstrap 区间只体现页面抽样不确定性，不包含模型训练随机性、不同训练样本选择及不同数据划分带来的变化。这一点应当明确。

## **6.4 字体统计中的不同分母需要进一步解释**

第 6 页报告：

- Small-type scalars：31,233；
- Small font mappings：30,998（表格中的 Unified Ideograph）；
- Large-type scalars：47,021；
- Large font mappings：46,910（表格中的 Unified Ideograph）。

这些数字可能完全合理，因为它们涉及不同字符集合：

- 全部 scalar；
- Unified Ideograph；
- PUA；
- 其他非汉字字符；
- 字体映射集合。

但目前表格和正文之间的统计口径不够直观。

建议增加一个简短注释，明确区分：

\\[ \text{All Body Scalars} \\]

\\[ \text{Unified Ideographs} \\]

\\[ \text{Font-mapped Scalars} \\]

并明确 Large 与 Small 字体集合是否存在重叠。

这能够避免读者误以为表格存在统计错误。

# **七、我建议作者进一步强化的核心学术观点**

如果只是完成前面所有修改，论文可以变得更加严谨。

但如果希望论文在学术思想上更有辨识度，我建议进一步突出以下三个观点。

## **7.1 古籍 OCR 的评价不应止步于 CER**

这是全文最值得强化的核心观点。

传统 OCR 通常将：

\\[ Image \rightarrow Text \\]

作为主要研究任务。

但古籍页面包含复杂的视觉和语义关系。

例如：

同一个字符序列，如果：

- 书名框边界错误；
- 双行小字阅读顺序错误；
- 字符被放到了错误的列；
- 圈点与目标字符失去关联；

那么即使 CER 很低，也不能认为 OCR 完整地恢复了原始文献。

我建议作者明确提出：

\\[ Q\_{\text{OCR}} = f( Q\_{\text{text}}, Q\_{\text{layout}}, Q\_{\text{alignment}}, Q\_{\text{relation}} ) \\]

其中：

- \\(Q\_{\text{text}}\\)：文本识别质量；
- \\(Q\_{\text{layout}}\\)：版面结构质量；
- \\(Q\_{\text{alignment}}\\)：文本与图像的定位质量；
- \\(Q\_{\text{relation}}\\)：特殊视觉和文献关系质量。

这不意味着四项指标应该简单加权为一个总分。

恰恰相反，我建议保持多维度独立评价。

因为不同应用场景对各个维度的需求不同。

例如：

- 全文检索更关注 Text；
- 版面复原更关注 Layout 和 Alignment；
- 文献校勘更关注 Text 和 Relation；
- 字体重建更关注 Alignment 和 Glyph Appearance。

这会使 KXZD 的评价框架具有超越单一数据集的参考价值。

## **7.2 逻辑排版与物理印刷应该是两个不同的重建目标**

这是我认为 v4 实验最值得提炼的发现。

古籍排版可以抽象为：

\\[ \text{Logical Layout} \rightarrow \text{Physical Printing} \rightarrow \text{Scanned Image} \\]

其中：

Logical Layout 描述：

- 字符顺序；
- 行列结构；
- 字符大小；
- 单元格位置；
- 书名分组。

Physical Printing 描述：

- 实际字形；
- 字符间距；
- 版框位置；
- 印刷变形；
- 墨迹和磨损。

Scanned Image 又引入：

- 扫描倾斜；
- 透视变形；
- 图像噪声；
- 分辨率变化。

因此，真正的页面重建至少需要考虑两个不同目标：

1. 逻辑排版重建；
2. 物理印刷几何重建。

当前 v4 的实验结果恰好说明，两者不能混为一谈。

建议在第 3 页增加这一概念框架，并在第 7–8 页的实验中与之对应。

## **7.3 KXZD 的长期价值在于成为历史文献的可追溯证据层**

这是我认为最具有数字人文意义的研究方向。

目前 KXZD 已经支持：

- 搜索文本定位到原始页面；
- 校改文本关联原始印刷单元格；
- 疑难字关联原始字形裁切；
- 书名文本关联框线和跨列关系。

这些能力共同构成一个可追溯的文献证据体系。

可以将其理解为：

## **Page-linked Evidence Model**

**Original Witness**

原始扫描页面与印刷字形

**Text Layer**

字符、转录、异体字

**Layout Layer**

位置、行列、书名框

**Editorial Layer**

校改、异文、文献解释、研究者注释

**Traceable Digital Edition**

可检索、可核对、可修订、可追溯

这实际上已经超出了 OCR 的传统范畴。

我认为这是论文可以在 Discussion 中强调的长期价值，但不建议现在就把它扩展成一个过于庞大的数字人文平台研究。

当前论文应该先把 Page-linked Dataset 做扎实。

# **八、与上一版相比，哪些修改已经足够，哪些还需要继续修改？**

这是本次审稿特别需要回答的问题。

我不建议作者无限制地扩充论文。v4 已经有 11 页，如果继续加入大量实验和背景介绍，可能反而削弱主线。

我建议按照以下标准判断是否需要继续修改。

## **修改状态评估**

**已经基本解决**

可以保留

- 将标题从 One-to-One Reconstruction 调整为 Page-Linked Dataset。
- 明确定义 occupied cell 与 occurrence 的双射。
- 区分图像定位、可编辑排版和视觉重建。
- 补充人工审核流程。
- 补充数据集分布与长尾统计。
- 补充字符、字体和 PUA 的分析。
- 补充基础重建实验。
- 补充跨集合测试。
- 诚实披露实验失败和研究限制。\

  **仍需实质性修改**

  优先处理
- 解释人工审核与坐标人工验证之间的关系。
- 对 119 页抽样提供真实的质量评估结果。
- 重新界定 13.38% CER 的实验性质。
- 避免将 0.934 Logical Slot F1 误解为页面重建准确率。
- 完善 760 个候选槽位的生成规则。
- 解释 400 页训练样本的选择依据。
- 补充字体 Dice 的配对统计与潜在数据重叠说明。
- 统一摘要、正文中的实验结果口径。\

  **有余力时进一步提升**

  增强贡献
- 建立 OCR 多维评价框架。
- 增加逻辑排版与物理几何之间的关系讨论。
- 深化历史字形身份与印刷实例的区分。
- 增加与 PAGE XML、TEI 的实际转换示例。
- 补充字体质量的可视化和统计评价。

# **九、模拟正式期刊审稿意见**

如果我是外部审稿人，我会给出以下评价。

## **Reviewer Report — KXZD v4**

**Recommendation**

Major Revision

**Overall assessment**

The revised manuscript presents a substantial improvement over its previous version. The authors have clarified the scope of one-to-one correspondence, formalized the annotation relationships, introduced a human-review workflow, and added empirical experiments for page reconstruction and OCR evaluation.

Particularly valuable is the distinction between image alignment, editable composition, and visual reconstruction. The page-linked examples also demonstrate a meaningful application beyond conventional character recognition, especially in preserving original printed evidence during textual emendation and character identification.

Nevertheless, several methodological issues remain. The reliability of the annotations is not yet quantitatively established by the reported human-review process. The high occupied-slot F1 should not be interpreted as equivalent to accurate pixel-level reconstruction. Furthermore, the cached OCR results and the scan-based reconstruction baseline represent different evaluation pipelines and should be distinguished more explicitly.

Overall, the dataset has considerable potential, but the authors should strengthen the evidence supporting annotation reliability and experimental validity before publication.

**Major Comments**

**1. Annotation reliability and verification.**

The authors report that 6,823 pages were approved by a second reviewer. However, all cell coordinates retain machine-proposal status, and only 411 pages have independently inspectable human-verified frame edges. The authors should clarify the exact scope of human review and provide quantitative results from the proposed 119-page adjudication sample.

**2. Interpretation of reconstruction metrics.**

The occupied-slot F1 of 0.934 contrasts sharply with the pixel detection F1 of 0.102. This suggests that logical grid assignment and physical localization represent substantially different levels of reconstruction. The manuscript should make this distinction explicit in the abstract and discussion.

**3. Independence of OCR evaluation.**

The reported 13.38% CER is obtained from cached predictions, and the authors acknowledge that prior exposure cannot be ruled out. This result should not be presented as equivalent to an independently controlled held-out benchmark. The relationship between this evaluation and the newly trained scan-based reconstruction model should be clarified.

**4. Experimental reproducibility.**

The generation of 760 candidate slots, the selection of 400 training pages, and the CNN architecture require more detailed documentation. The authors should provide sufficient information to reproduce the reported results.

**5. Font evaluation.**

The reported Dice improvement is encouraging, but possible overlap between font construction sources and evaluation scans limits the strength of the conclusion. Paired statistical analysis and clearer separation of in-sample and independent evaluation are recommended.

**Minor Comments**

- Clarify the distinction between cells, glyphs and occurrences.
- Explain the different denominators used in font coverage statistics.
- Improve the description of the collection-level split.
- Report the uncertainty associated with only two training seeds.
- Clarify the semantic scope of framed-text groups.
- Provide explicit licensing information where available.

# **十、最终修改策略：我建议只再进行一轮有针对性的实质性修改**

我认为 v4 不需要重新组织整个论文，也不需要再增加一个复杂的 OCR 模型。

真正需要做的是把现有证据链补完整。

我建议分成以下四项任务。

## **P0：必须完成**

| 任务        | 具体修改                           | 预期效果      |
| --------- | ------------------------------ | --------- |
| 1. 标注质量   | 公开 119 页抽样审核结果                 | 证明标注可信度   |
| 2. OCR 评价 | 重新界定缓存 CER 的性质                 | 避免实验结论夸大  |
| 3. 重建指标   | 明确 Slot F1 与 Pixel F1 的区别      | 建立正确的评价逻辑 |
| 4. 审核流程   | 明确 reviewed、corrected、verified | 消除质量定义歧义  |

## **P1：强烈建议完成**

| 任务      | 具体修改            | 预期效果      |
| ------- | --------------- | --------- |
| 5. 候选槽位 | 解释 760 个槽位的生成规则 | 提升可复现性    |
| 6. 数据划分 | 解释 400 页训练子集    | 说明实验设计合理性 |
| 7. 字体评价 | 增加配对 Dice 分析    | 提高字体实验可信度 |
| 8. 摘要   | 区分不同实验管线        | 避免误导读者    |

## **P2：可选增强**

- 增加 OCR 多维评价框架。
- 讨论逻辑网格与物理几何之间的差异。
- 深化 PUA 与历史字形身份的讨论。
- 增加字体重建的独立测试。

# **十一、最终审稿结论**

我最后从三个层面评价这篇论文。

### **1. 从中文古籍 OCR 领域看**

KXZD 的价值不在于它能否在某个测试集上达到特别低的 CER。

它的独特性在于，它试图解决传统 OCR 数据集往往没有完整解决的问题：

**识别出来的文字，能否准确地回到它原本所在的印刷位置，并保留它与其他文字、版面和特殊标记之间的关系？**

这是一个值得研究的问题。

而且《康熙字典》本身具有非常适合研究这一问题的特征：

- 大字与双行小字并存；
- 引文和书名框复杂；
- 跨列文本较多；
- 罕见字与异体字丰富；
- 版心和正文具有不同的阅读规则；
- 页面整体版式相对规则，但局部结构复杂。

因此，选择武英殿本作为研究对象是有合理性的。

### **2. 从数据集论文的发表标准看**

v4 已经具备一篇数据集论文比较重要的组成部分：

- 明确的数据来源；
- 可形式化的标注体系；
- 数据规模和分布统计；
- 字符及字体资源；
- 人工审核流程；
- 基础模型实验；
- 跨集合评价；
- 具体应用案例；
- 局限性和版权说明。

现在的主要问题不再是缺少章节，而是部分章节的证据还不够强。

尤其是：

- 标注质量尚未得到充分量化；
- 缓存 OCR 的独立性存在疑问；
- 逻辑网格定位与物理图像定位之间的差异很大；
- 字体评价尚未充分排除数据来源重叠。

这些都是可以通过补充实验和改进表述解决的问题。

### **3. 从长期研究价值看**

我认为这篇论文最值得发展的方向，是建立一种以原始印刷页面为中心的历史文献数字化范式。

传统数字化通常关注：

\\[ \text{Image}\rightarrow\text{Text} \\]

而 KXZD 所探索的是：

\\[ \text{Image} \leftrightarrow \text{Text} \leftrightarrow \text{Layout} \leftrightarrow \text{Historical Glyph} \leftrightarrow \text{Editorial Evidence} \\]

这使得数字文本不仅能够被搜索，还能够被核查、修订和追溯。

尤其是第 9 页展示的三个案例，已经说明 KXZD 不只是一个字符识别数据集，它能够为古籍校勘提供原始印刷证据的定位基础。

## **最终结论**

# **值得继续投稿准备**

**我对 v4 的总体评价明显高于 v3。**

v3 的主要问题是：研究目标有价值，但没有充分建立概念、数据质量和实验之间的逻辑联系。

v4 已经解决了其中的大部分问题，并且形成了比较清晰的学术主线。

现在最重要的是补齐三个证据：

1. 证明标注足够可靠。
2. 证明实验结果具有正确的解释边界。
3. 证明 Page-linked Reconstruction 是真实、可复现且具有实际价值的任务。

**不建议继续无节制地扩充论文。建议围绕这三个问题完成最后一轮修改。**

我还有一个特别重要的建议：**不要试图把 0.934、13.38% 这些数字包装成论文最主要的成果。**

真正值得强调的发现，是逻辑排版恢复、物理字符定位和文本识别之间存在显著差异，而 KXZD 能够将这些不同层面的任务放在同一个页面关联体系中进行研究。

这比单纯追求一个漂亮的 OCR 指标更有学术价值。

如果这一点能够在摘要、引言、实验和结论中形成一致的论证，论文的整体说服力还会有一次明显提升。

KXZD-v4.pdf