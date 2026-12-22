# **KXZD 论文草稿深度审稿意见**

**论文标题：** *KXZD: A Dataset for One-to-One Reconstruction of the Wuyingdian Kangxi Dictionary*

**审稿视角：** 中文古籍数字化、古籍 OCR、文档图像分析（Document Image Analysis）、历史文献数据集建设、Unicode 汉字编码与数字人文。

**总体审稿结论：建议大修（Major Revision）。**

我认为，这篇论文具有比较明确的学术价值，而且其价值并不主要在于数据集规模，而在于作者试图解决一个长期被传统古籍 OCR 研究忽略的问题：

**古籍 OCR 的目标不应仅仅是从图像中提取字符序列，还应该建立字符、版面结构、印刷位置和文献语义之间可以相互追溯的关系。**

这是论文最值得肯定的学术出发点。

不过，从资深审稿人的角度看，当前稿件存在一个比较明显的矛盾：论文提出了一个具有较高 ambition 的研究目标——One-to-One Reconstruction，但目前提供的证据主要是数据集规模、标注类型、字符覆盖率和若干典型页面展示，尚不足以充分证明数据集能够实现其所宣称的重建能力。

尤其需要注意的是，**数据集的规模、标注的丰富程度、标注的可信程度，以及最终重建结果的可靠程度，是四个不同层次的问题。** 当前论文对前两个层次的展示比较充分，对后两个层次的论证明显不足。

下面按照正式学术审稿的逻辑展开。

# **一、论文的核心贡献及学术定位**

## **1.1 论文究竟解决了什么问题？**

论文不是提出一种新的 OCR 模型，而是发布一个针对《康熙字典》武英殿本的数据集 KXZD。

根据论文第 1–2 页，版本 0.0.2 包含：

# **7,738**

目录中的页面记录

# **7,658**

可用扫描图像

# **6,824**

JSON 标注页面

# **48,656**

不同 Unicode 汉字

主要标注对象

| 标注对象    | 数量        |
| ------- | --------- |
| 大字单元格   | 58,356    |
| 小字单元格   | 2,188,268 |
| 书名框组    | 219,032   |
| 书名框可见片段 | 238,049   |
| 圈点大字    | 5,348     |
| 显式空白单元格 | 54,243    |

数据来源：论文摘要及第 2–3 页。

KXZD-v3.pdf



从标注体系来看，论文涉及七类相互关联的信息：

1. 页面级结构：版框、版心与折口区域。
2. 行列级结构：大字行、小字行及其布局。
3. 单元格级结构：字符所在位置、边界框、网格位置。
4. 文本级结构：按照古籍阅读顺序组织的字符序列。
5. 特殊标记：圈点大字。
6. 书名标记：书名框、框线片段及其对应文字。
7. 折口文字：独立于正文的版心侧文字记录。

这实际上形成了一个从页面到字符、从视觉空间到逻辑文本的多层次数据模型。

## **1.2 真正有价值的创新在哪里？**

我认为可以归纳为三个方面。

**第一，将传统 OCR 中相互分离的任务整合到统一的标注体系。**

传统古籍 OCR 研究通常分别关注：

- 文字检测与识别；
- 版面分析；
- 阅读顺序恢复；
- 字符级定位；
- 特殊版式元素识别。

KXZD 的价值在于，这些信息不是分别来自不同数据集，而是存在于同一张扫描页面，并且通过标注关系连接起来。

例如，一个小字字符可以同时追溯到：

- 所属页面；
- 所属文字列；
- 所属文字区域；
- 所属单元格；
- 在正文转录中的位置；
- 是否属于某个书名框。

这比简单地提供图像和对应 TXT 文本具有更高的数据组织价值。

**第二，强调字符与物理印刷位置之间的可追溯关系。**

论文第 1 页提出：

> Every recorded occurrence has an address in the scan and a corresponding place in an editable setting.

这是全文最重要的一句话。

它将古籍 OCR 从单纯的文本识别问题提升到了数字化文献重建问题。

特别是对于古籍研究，两个字符即使转录结果相同，也可能因为版面位置、字体大小、框线关系和阅读顺序不同而具有不同的文献意义。

**第三，重视罕见字形与历史字体的保留。**

论文记录了 189 个项目私用区字符，在正文中出现 235 次，并提供武英殿字体资源。

这具有实际价值。

对于《康熙字典》这样的文献，字符识别的困难并不只是现代汉字字符分类数量庞大，更重要的是：

- 历史异体字；
- 罕见字；
- 古籍特有字形；
- 现代 Unicode 中没有独立编码的字形；
- 同一编码在不同字体中的字形差异。

作者没有简单地将无法编码的字符替换成相似的现代汉字，而是采用 PUA（Private Use Area）记录，这一处理方向值得肯定。

**初步判断：论文具有数据集论文的发表潜力，且其核心贡献应当定位为面向古籍页面重建的多层次关联标注数据集，而不是一个单纯的大规模汉字 OCR 数据集。**

# **二、论文的主要优点**

## **2.1 研究问题具有较强的学术洞察力**

论文最值得肯定的是，它意识到了传统 OCR 评价体系存在的局限。

例如，一个 OCR 系统可能获得很低的字符错误率（CER），但仍然存在以下问题：

- 将书名中的文字识别成普通正文；
- 将折口文字识别成正文；
- 丢失字符原本所在的列；
- 无法恢复跨列书名；
- 将两个相邻书名合并；
- 丢失圈点标记；
- 无法恢复大字与小字的层级关系。

这说明 CER 并不能完整反映古籍 OCR 的质量。

论文第 6 页对此有明确表述：

> A model that obtains a good character error rate can still put a citation in the wrong column or lose a title boundary.

这是一个非常重要的判断。

从研究方法论上说，作者实际上提出了一个值得进一步发展的观点：

**古籍 OCR 的正确性不仅是字符序列的正确性，也是文献结构关系的正确性。**

这一点有可能成为论文区别于普通历史文献 OCR 数据集的重要学术贡献。

## **2.2 标注粒度较细，具有较好的研究扩展性**

论文将单元格（Cell）定义为排版位置，而不是简单地将字符与矩形框绑定。

这一区分非常重要。

例如：

- 一个单元格可能对应一个字符；
- 一个单元格可能包含多个 Unicode scalar value；
- 一个单元格可能是显式空白；
- 一个字符可能存在上下错位或特殊排版；
- 字符的视觉位置不一定等于标准网格位置。

这种设计避免了将古籍排版过度简化为普通的字符检测任务。

尤其值得肯定的是，作者保留了 54,243 个显式空白单元格。

传统 OCR 数据集通常只标注实际存在的字符，而忽略空白位置。但对于页面重建而言，空白本身也是排版信息。

例如，缺少一个空白单元格的标注，可能导致后续排版重建时字符位置发生偏移。

因此，这一设计具有较好的前瞻性。

## **2.3 对书名框关系的处理具有特色**

论文第 2 页及第 5 页展示了书名框标注。

这里有两个很好的案例：

- 第 312 页中，“唐韻”和“韻會”文字相邻，但分别属于不同书名框；
- “史記儒林傳”跨越两列，但仍然属于同一个书名框。

[10. 康煕字典｜東京都立図書館](https://images.openai.com/static-rsc-4/QtNip82Zdy3H_I4p3jCE_W7xeRxSNOluIUjfgKHP-uDV1kF-gsbVXlaNJw-HDb99YXQ7JfGIsJCQ4Q_V8UtnHUDzpYyvBOUaKzch9s-jiZjJ7fQvQv8ilS4TzYneb6CJIj9tMWUaq2tG8ypA6CbzMjgX04t7FdJN5KIhlgSSkg4?purpose=inline)

[library.metro.tokyo.lg.jp](https://www.library.metro.tokyo.lg.jp/collection/features/digital_showcase/004/10/index.html?utm_source=chatgpt.com)

这两个例子揭示了一个非常重要的问题：

**文字序列中的邻接关系，不等于文献语义中的从属关系。**

如果仅仅依赖文本序列，无法可靠判断两个相邻的书名是否属于同一个引用对象。

而通过框线片段及其关联关系，可以将视觉证据与文本分组联系起来。

这类标注对于古籍引文识别、书名实体提取、文献知识图谱构建等后续研究都具有潜在价值。

## **2.4 对 Unicode 覆盖率的统计具有一定参考价值**

论文统计了 Unicode 18.0 Unified_Ideograph 字符集合。

| 统计项目         | 数量      |
| ------------ | ------- |
| Unicode 汉字总量 | 101,997 |
| 数据集包含的不同汉字   | 48,656  |
| 覆盖率          | 47.70%  |
| 项目私用区字符类型    | 189     |
| 项目私用区字符出现次数  | 235     |

其中，Plane 0 的覆盖率为 83.11%，Plane 2 为 42.14%，Plane 3 为 0.19%。

这表明数据集不只是包含常见汉字，还包含了相当数量的扩展区汉字。

对于需要处理罕见汉字的 OCR 研究而言，这是一个值得关注的特征。

另外，作者区分了：

- Unicode 字符编码覆盖率；
- 字体映射数量；
- 字体轮廓差异；
- 项目私用区字符。

这种区分是正确的。因为字体能够显示一个字符，并不意味着该字符实际出现在数据集中；字符编码存在，也不意味着扫描图像中的字形能够被正确识别。

## **2.5 作者对数据质量问题没有刻意回避**

第 6 页是论文比较诚实的部分。

作者明确披露：

- 6,824 页的版面几何均标记为机器提议；
- 411 页的版框几何经过人工处理；
- 6,413 页的版框几何仍为机器提议；
- 仅 411 页的版框边缘经过人工验证；
- 所有页面的折口区域均未经过审核。

这比简单宣称数据集拥有数百万高质量标注更加严谨。

作者还明确指出，目前没有训练模型的基准实验。

这种对数据质量边界的披露是值得保留的。

不过，这也恰好引出了论文目前最主要的问题。

# **三、论文的核心问题与不足**

以下部分是我认为真正决定论文能否达到较高学术发表标准的内容。

我将问题分为五个层次：研究定位、数据质量、标注体系、实验验证和学术论证。

## **3.1 最核心的问题：One-to-One Reconstruction 的定义不够严谨**

重大问题 1

这是我认为整篇论文最需要修改的地方。

论文标题使用：

*One-to-One Reconstruction*

但正文对这一概念的解释是：

> Every recorded occurrence has an address in the scan and a corresponding place in an editable setting.

这个定义实际上包含两个不同的概念：

1. 图像中的每个已记录字符都能够定位到对应的物理位置。
2. 图像中的每个已记录字符都能够在可编辑的排版结果中找到对应位置。

这两个概念分别对应：

- Image-to-Text Alignment；
- Text-to-Layout Reconstruction。

它们并不完全等价。

### **问题一：一对一究竟是字符级、单元格级还是页面级？**

论文中实际上存在多种映射关系：

| 对象     | 映射关系                  |
| ------ | --------------------- |
| 图像字符区域 | 字符单元格                 |
| 字符单元格  | Unicode scalar values |
| 单元格    | 网格位置                  |
| 字符序列   | 阅读顺序                  |
| 书名文字   | 书名框及其片段               |
| 页面     | 可编辑排版结果               |

其中，一个单元格可以包含多个 Unicode scalar values。

这意味着，单元格与 Unicode 字符并非始终一对一。

另外，一个书名框可以跨越多个列，一个书名也可能包含多个视觉框线片段。

因此，严格来说，数据集中的关系是一个多层次、多对多关联结构，而不是真正意义上的一对一映射。

**建议：明确区分字符、单元格、视觉区域、文本序列和排版对象五个层次。**

最好在论文中给出一个形式化定义。

例如：

设页面图像为 \\(I\\)，标注集合为 \\(A\\)，重建结果为 \\(R\\)。

可以定义：

\\[ A = \\{(b_i,c_i,p_i,o_i,m_i)\\}\_{i=1}^{N} \\]

其中：

- \\(b_i\\)：字符或单元格的图像边界框；
- \\(c_i\\)：字符编码；
- \\(p_i\\)：网格位置；
- \\(o_i\\)：阅读顺序；
- \\(m_i\\)：所属排版及特殊标记关系。

然后定义重建过程：

\\[ R = \mathcal{G}(A,F) \\]

其中 \\(F\\) 是对应字体资源。

这样就能够明确：

- 哪些信息来自原始图像；
- 哪些信息来自人工或机器标注；
- 哪些信息是重建算法生成的；
- 哪些视觉属性不在重建目标之内。

如果作者不准备对重建过程进行形式化研究，那么我反而建议慎重考虑标题中的 One-to-One Reconstruction，避免标题所表达的贡献超过论文实际证明的范围。

### **问题二：One-to-One 是否意味着完整覆盖？**

论文有 7,738 个页面记录，但只有 6,824 页具有 JSON 标注。

\\[ \frac{6824}{7738}\times100\\%\approx88.19\\% \\]

即约 11.81% 的目录记录没有进入当前标注集合。

此外，7,658 张可用图像中，也有部分尚未标注。

因此，需要明确 One-to-One 的适用范围：

- 是针对全部目录页面？
- 是针对所有扫描图像？
- 还是仅针对 6,824 个已标注页面？
- 是针对每一个已标注字符？
- 是否包括书名、折口、圈点等特殊对象？

建议在摘要和引言中明确限定。

否则，审稿人可能会质疑：既然不是完整页面覆盖，为什么使用 One-to-One 这一容易产生完整性暗示的概念？

## **3.2 标注质量缺乏足够的实证证明**

重大问题 2

这是整篇论文最严重的技术性问题。

作者在第 6 页披露了标注状态：

| 标注项目 | 人工验证情况                   |
| ---- | ------------------------ |
| 版面几何 | 6,824 页均为机器提议            |
| 版框几何 | 411 页人工处理，6,413 页机器提议    |
| 版框边缘 | 411 页人工验证，6,413 页未标注验证状态 |
| 折口区域 | 6,824 页全部未审核             |

这组数据非常重要。

因为它意味着：论文虽然提供了大量标注，但目前不能直接将全部标注视为 Ground Truth。

### **2.2.1 机器提议与人工标注之间的界限不清晰**

论文使用了 Machine-proposed、Human-derived、Human-verified 等术语。

但没有进一步说明：

- 机器提议由什么算法生成？
- 是否使用传统图像处理？
- 是否使用深度学习模型？
- 机器提议之后是否经过人工修正？
- 人工处理与人工验证有什么区别？
- 人工验证是否逐个检查所有边界？
- 是否存在机器生成、人工局部修改但未完整审核的情况？

这些问题直接影响标注的可信度。

例如，一条机器生成的版框边缘可能存在 5–10 像素的偏差。

对于字符识别而言，这个误差可能不大；但对于页面重建而言，它可能导致：

- 字符间距异常；
- 列边界错位；
- 字符与框线重叠；
- 原始版面比例失真。

因此，不能只披露标注来源，还需要报告标注的实际精度。

### **2.2.2 缺少标注精度评估**

建议作者至少选取具有代表性的人工审核子集，进行以下评价：

| 标注对象  | 建议评价指标                  |
| ----- | ----------------------- |
| 页面版框  | IoU、边界偏差                |
| 文字行区域 | IoU、Precision、Recall    |
| 字符单元格 | IoU、中心点偏差               |
| 阅读顺序  | Kendall's tau 或顺序准确率    |
| 字符转录  | CER、准确率                 |
| 书名框   | Grouping F1、Boundary F1 |
| 圈点标记  | Precision、Recall、F1     |
| 折口文字  | CER、字符级准确率              |

其中，字符单元格的评价尤其值得注意。

因为古籍页面通常存在规则性排版，单纯计算 IoU 可能不能很好反映字符位置是否准确。

建议同时报告：

\\[ E\_{\text{center}} = \frac{1}{N} \sum\_{i=1}^{N} \frac{\\|c_i-\hat c_i\\|\_2}{d_i} \\]

其中：

- \\(c_i\\)：真实单元格中心；
- \\(\hat c_i\\)：预测单元格中心；
- \\(d_i\\)：对应单元格的参考尺寸。

这样可以避免不同扫描分辨率对评价结果产生过大影响。

### **2.2.3 缺少人工标注一致性分析**

即使作者的标注全部经过人工审核，也不意味着标注必然正确。

对于书名边界、异体字识别、特殊排版、跨列关系等任务，不同标注人员可能产生不同判断。

建议：

1. 抽取一定比例页面，由至少两位标注人员独立标注。
2. 对比字符识别、区域边界和关系标注。
3. 对存在争议的样本进行专家仲裁。
4. 报告一致性指标。

例如：

- Cohen's Kappa：分类标签；
- IoU：几何标注；
- F1：对象匹配；
- Krippendorff's Alpha：适用于多种标注情形。

这里需要特别强调：

**字符转录正确，不代表版面关系正确；版面几何正确，也不代表字符身份正确。**

这几类质量必须分别评估。

## **3.3 数据集的标注体系尚未充分形式化**

重要问题 3

论文展示了丰富的标注对象，但主要通过文字描述来解释其含义。

对于一个希望成为后续研究基础的数据集而言，标注本体（Annotation Ontology）应当是论文的重要组成部分。

目前缺少一个能够完整展示对象、属性和关系的形式化模型。

### **3.3.1 建议补充完整的标注关系图**

例如，建议将数据集抽象为如下结构：

**Page / Half-leaf**

页面身份、扫描图像、版框

**Body Region**

正文区域

**Fold Region**

折口区域

**Layout Structure**

Columns / Lines / Runs

**Cell / Glyph**

Bounding Box / Grid Position / Unicode

**Text Order**

转录与阅读顺序

**Special Relations**

书名框、圈点等

这张图只是建议性的概念模型，并非对作者现有 JSON Schema 的还原。

作者应当进一步解释以下问题：

**第一，实体之间的关系是否具有明确约束？**

例如：

- 一个 Glyph 是否只能属于一个 Cell？
- 一个 Cell 是否可以对应多个字符？
- 一个 Glyph 是否可以属于多个特殊标记？
- 一个 Title Group 是否可以跨越多个 Column？
- 一个 Frame Fragment 是否可以属于多个 Title Group？

这些关系应该通过明确的 cardinality 进行描述。

**第二，是否存在层次结构与阅读顺序之间的冲突？**

古籍页面可能存在：

- 纵向阅读；
- 双行小字；
- 夹注；
- 跨列书名；
- 版心文字。

这些对象的空间顺序与逻辑阅读顺序未必一致。

因此，建议将：

- Spatial Hierarchy；
- Reading Order；
- Semantic Grouping；

明确区分，而不是将它们混合在同一条字符序列中。

### **3.3.2 缺少与现有标准数据格式的兼容性分析**

论文第 1 页提到了 TEI 和 PAGE XML，但没有深入说明 KXZD 与这些格式的关系。

这会引发一个重要问题：

为什么需要专门设计 KXZD，而不是在 PAGE XML 或 TEI 的基础上扩展？

建议增加一张比较表：

| 能力       | PAGE XML | TEI | KXZD |
| -------- | -------- | --- | ---- |
| 页面图像关联   | 支持       | 支持  | 支持   |
| 区域与字符定位  | 支持       | 可表达 | 支持   |
| 阅读顺序     | 支持       | 支持  | 支持   |
| 字符级网格位置  | 需扩展      | 需扩展 | 原生记录 |
| 显式空白单元格  | 需扩展      | 可表达 | 原生记录 |
| 书名框线片段关系 | 需扩展      | 需扩展 | 原生记录 |
| PUA 字符注册 | 需扩展      | 可表达 | 专门支持 |
| 古籍大、小字层级 | 需扩展      | 可表达 | 专门支持 |

这里的比较需要通过实际 Schema 和标准规范验证，不能仅凭概念推断。

另外，建议提供从 KXZD 到 PAGE XML 或 TEI 的转换示例。

这样能够证明数据集不仅可以在作者自己的工具中使用，而且具有一定的生态兼容性。

## **3.4 数据集的实验验证不足，缺少真正的 Benchmark**

重大问题 4

论文第 6 页明确表示：

> It reports no learned-model benchmark.

从数据集论文的角度，这并非绝对不可接受。

但当前论文的其他部分反复强调数据集支持：

- Layout Recognition；
- Text Recognition；
- Reading Order；
- Page Reconstruction；
- Edition Comparison。

既然提出了这些用途，就应该至少通过一些实验说明数据集确实能够支持这些任务。

我不建议作者为了发表而训练一个复杂的 OCR 模型。

但建议至少增加一个基础实验章节。

### **建议的最低限度实验**

| 实验    | 目的              | 建议评价指标        |
| ----- | --------------- | ------------- |
| 字符识别  | 验证文本标注可用于 OCR   | CER、WER       |
| 字符检测  | 验证 Cell 标注可用于检测 | mAP、Recall    |
| 版面分析  | 验证区域标注可用于布局识别   | mAP、IoU       |
| 阅读顺序  | 验证文本顺序标注        | Kendall's tau |
| 书名框识别 | 验证复杂分组关系        | Grouping F1   |
| 页面重建  | 验证整体数据价值        | 几何误差、结构准确率    |

其中，我认为最重要的是页面重建实验。

### **为什么页面重建实验比普通 OCR 实验更重要？**

因为它能够直接验证论文的核心主张。

假设输入一张扫描页面：

\\[ I \rightarrow \text{OCR + Layout Analysis} \rightarrow R \\]

其中 \\(R\\) 是重建页面。

那么应该比较：

- 原始图像；
- 数据集标注生成的参考重建结果；
- 模型预测生成的重建结果。

可以从三个维度评价：

1. **几何保真度**：字符位置、大小、间距、行列布局。
2. **文本保真度**：字符身份、阅读顺序、空白位置。
3. **结构保真度**：书名框、圈点、折口和大、小字层级。

特别需要区分两种重建：

- Annotation-driven Reconstruction：直接利用标注生成页面。
- Model-driven Reconstruction：利用模型预测结果生成页面。

前者证明数据集可以支持页面重建，后者才真正证明数据集可以用于训练和评价自动重建系统。

这一区分能够避免将人工标注的可视化结果误认为模型能力。

### **还应增加训练集、验证集和测试集划分**

论文没有明确介绍数据集的划分策略。

这对于一个计划用于模型训练和评价的数据集而言是明显缺陷。

特别是《康熙字典》具有高度重复的版式和大量重复文字。

如果直接随机按字符或单元格划分训练集和测试集，可能出现严重的数据泄漏。

例如：

- 同一页面的相邻区域进入不同集合；
- 同一叶片的不同裁切区域进入不同集合；
- 同一版式模板同时出现在训练集和测试集；
- 相同字符的相同印刷字模在训练集和测试集中重复出现。

建议至少采用页面级划分，并考虑按卷、册或扫描来源分组。

如果要检验模型对不同字形和不同页面结构的泛化能力，还可以增加：

- In-domain Test；
- Cross-collection Test；
- Rare-character Test；
- Layout Generalization Test。

这会显著增强数据集的研究价值。

## **3.5 数据集规模很大，但尚未充分证明其独特性**

重要问题 5

论文引用了 M5HisDoc、SCUT-CAB、历史文献 OCR、古籍版面分析等相关工作。

但相关工作主要停留在背景介绍，缺少充分的定量对比。

这是一个值得警惕的问题。

因为目前古籍数字化领域已经存在不少历史文献数据集。

作者需要回答：

**KXZD 相比已有数据集，究竟增加了哪些以前没有被系统记录的信息？**

例如：

| 比较维度    | 需要回答的问题         |
| ------- | --------------- |
| 数据规模    | 页面数、字符数、字符类别数   |
| 数据来源    | 是否为同一版本、同一刻本    |
| 版式复杂度   | 是否包含双行小字、书名框、折口 |
| 标注粒度    | 页面级、行级、字符级、单元格级 |
| 语义关系    | 是否存在跨列书名分组      |
| 特殊符号    | 是否包含圈点、空白位置     |
| Unicode | 是否记录罕见字和 PUA    |
| 标注质量    | 是否人工验证、是否有质量评估  |
| 可重建性    | 是否能够从标注恢复排版     |

我认为 KXZD 真正的差异化优势不应该是：

> 我们有 200 多万个字符单元格。

而应该是：

> 我们将古籍页面的视觉布局、字符位置、阅读顺序和文献结构关系统一记录，使其能够从数字文本反向追溯到原始印刷页面。

这是一个更有说服力的学术定位。

# **四、关于 Unicode、字体和罕见字处理的专项审稿意见**

这是论文比较有特色的部分，也是我认为作者可以进一步挖掘的学术方向。

## **4.1 Unicode 覆盖率的统计方法需要更严谨地解释**

论文报告 48,656 个不同的 Unified Ideograph，占 Unicode 18.0 汉字集合的 47.70%。

这个统计有一定参考价值，但有三个问题。

**问题一：不同编码不等于不同字形。**

一个字符可能存在多个历史字形，而这些字形可能共用同一个 Unicode 编码。

反过来，两个不同编码的字符也可能在某个历史版本中具有非常接近的字形。

因此：

\\[ \text{Unicode Coverage} \neq \text{Glyph Coverage} \\]

论文虽然在第 4 页承认了这一点，但还可以进一步解释。

**问题二：字符覆盖率不等于字符出现频率覆盖率。**

假设数据集中有：

- 48,656 种不同汉字；
- 2,248,370 个正文 Unicode scalar values。

那么，统计字符类型覆盖率与统计字符出现次数覆盖率，是两个不同的指标。

建议增加：

- Unique Character Coverage；
- Token Frequency Distribution；
- Character Frequency Coverage；
- Rare Character Distribution。

特别是建议报告出现频率为 1、2–5、6–10、10 次以上的字符数量。

这能够揭示数据集是否存在长尾分布问题。

**问题三：Unicode 18.0 作为分母，需要考虑版本演进。**

论文使用 Unicode 18.0.0 作为统计基准是合理的，但建议同时保留：

- Unicode 版本；
- Unified_Ideograph 属性定义；
- 兼容汉字是否纳入；
- 各扩展区的统计口径；
- 数据集统计脚本。

尤其应该明确 Unicode 18.0 的覆盖率只是针对一个编码字符集合的统计，而不是《康熙字典》字形系统的完整度量。

## **4.2 PUA 设计需要提供更完整的字符学信息**

论文记录了 189 个项目私用区字符，并且提供对应字体。

我认为这是一个值得深入发展的贡献。

但是，目前的描述还比较简单。

一个 PUA 字符不仅仅是一个临时编码，它应该有相对完整的字符身份记录。

建议每个 PUA 字符至少提供：

| 字段                 | 说明        |
| ------------------ | --------- |
| PUA Code Point     | 项目私用区编码   |
| Source Page        | 原始页面      |
| Cell Index         | 对应单元格     |
| Source Crop        | 原始图像裁切    |
| IDS                | 表意文字描述序列  |
| Glyph Description  | 字形描述      |
| Related Characters | 相关异体字或近似字 |
| Research Status    | 考释状态      |
| Font Mapping       | 对应字体映射    |

尤其需要区分：

- 已确定身份但尚未编码的字；
- 无法确定身份的字；
- 已有 Unicode 编码但武英殿字形特殊的字；
- 同一个 Unicode 字符在不同版本中存在字形差异的情况。

这几种情况不应该全部使用同一种 PUA 策略。

例如，已经有 Unicode 编码的字符，如果只是字形具有历史特征，更适合通过字体或字形变体机制解决，而不是简单地赋予新的 PUA 编码。

这不仅是 OCR 问题，还涉及文字学、古文字学、字符编码标准和数字文献长期保存问题。

## **4.3 字体资源的贡献没有充分展示**

论文报告了字体映射数量：

- Large face：49,457；
- Plane 0 small face：30,861；
- Plane 2 small face：61,255；
- Plane 15 small face：42,620。

并报告了与对应普通小字字体之间的字形差异数量。

这些统计很有价值，但目前有一个明显缺陷：

**字体映射数量并不能证明字体复原质量。**

建议增加一组实际对比：

1. 普通宋体或其他通用字体；
2. 武英殿本原始扫描字形；
3. 项目重建字体；
4. 字体渲染后的页面。

特别建议挑选以下典型字符：

- 常见汉字；
- 罕见异体字；
- PUA 字符；
- 多组件结构汉字；
- 大字与小字之间存在明显字形差异的字符。

并对字体质量进行人工评价或图像相似性分析。

此外，论文第 4 页提到字体轮廓变化，但没有说明变化是来自：

- 原始字形描摹；
- 扫描图像提取；
- 字形结构修正；
- 字体风格统一；
- 人工设计。

建议补充字体构建流程。

如果字体本身是论文的重要数据资源，最好将字体生成和验证方法作为一个独立小节。

# **五、论文组织、图表与学术表达方面的问题**

## **5.1 引言中的研究空白论证不够充分**

引言介绍了现有数据集和相关研究，但没有充分解释：

为什么已有古籍 OCR 数据集无法满足本研究的需求？

尤其是引用了 SCUT-CAB、M5HisDoc、2025 年历史文献数据集和 EvaHan2026 等工作，却没有建立清晰的比较关系。

建议在引言末尾明确提出三个研究空白：

1. 缺少将字符级定位、阅读顺序和版面结构统一关联的数据集。
2. 缺少能够保留特殊排版关系的古籍细粒度标注。
3. 缺少能够将数字文本与原始印刷字形进行可追溯关联的字符资源。

然后逐一解释 KXZD 如何解决这些问题。

## **5.2 Figure 1 的视觉展示不错，但不足以证明数据质量**

第 3 页 Figure 1 展示了原始扫描、标注区域以及根据单元格重排后的页面。

论文第 3 页 Figure 1

[1. 康煕字典｜東京都立図書館](https://images.openai.com/static-rsc-4/HGwl2LJyfSXlArvmI3lnu9LugtxyXjrRXwTrTb8eFcjPyyspIxTj2ShXATvgE6tj2VK-QIVMHFJmt6Qg2c8bLdwT3iVTMJkwNqgH4dTZQ0J2pKdkFWNgiLR55nxcWJbdj0P6R4driszvqIA7MbJgeMaVqmD-IXcALFFNZJVyqek?purpose=inline)

[library.metro.tokyo.lg.jp](https://www.library.metro.tokyo.lg.jp/collection/features/digital_showcase/016/01/index.html?utm_source=chatgpt.com)

这张图具有很好的展示效果。

但需要指出：

右侧的 Body Reset by Cell 是直接使用已有标注生成的渲染结果，不是模型预测结果。

因此它证明的是：

- 标注包含足够的信息来生成一个结构化排版结果；
- 数据结构能够将文本与单元格关联起来。

但不能证明：

- 标注边界完全准确；
- 识别模型能够恢复原始页面；
- 生成结果与原始印刷页面具有较高视觉保真度。

建议增加一组原始页面与重建页面的差异图，标出：

- 几何偏差；
- 文字识别错误；
- 字体差异；
- 版面结构差异。

这样 Figure 1 才能够承担更强的论证作用。

## **5.3 Figure 2 的统计图表还可以进一步改进**

第 4 页 Figure 2 主要展示标注数量和 Unicode 覆盖率。

但当前图表存在一个问题：不同统计量的性质不完全相同。

例如：

- Body cells；
- Small cells；
- Large cells；
- Title groups；
- Frame fragments；
- Circled glyphs；
- Explicit blanks。

这些对象之间并非完全互斥。

例如，Title Group 与 Frame Fragment 是包含关系。

如果仅使用柱状图展示数量，容易让读者误以为它们属于同一个统计维度。

建议将图表拆分为：

1. Annotation Inventory；
2. Unicode Coverage；
3. Annotation Hierarchy。

第三部分可以展示各类标注对象的层级及关联关系。

## **5.4 缺少数据集样本分布分析**

目前论文主要报告总量。

但没有充分描述数据集的内部复杂度。

建议增加：

- 每页平均字符数量；
- 每页大字、小字数量分布；
- 每页书名框数量；
- 每页圈点数量；
- 单列平均字符数量；
- 不同卷册之间的字符分布；
- 不同页面之间的版式变化。

尤其建议增加字符频率分布图。

因为 48,656 个不同汉字看起来很多，但如果大量罕见字只出现一次，那么训练模型时仍然会面临严重的类别不平衡问题。

此外，还应报告各类特殊关系的分布，而不仅是总数量。

## **5.5 结论部分存在一定程度的重复**

论文第 7 节基本重复摘要和前文的主要数据规模。

建议结论减少数字重复，转而总结：

- 数据集的核心学术贡献；
- 与现有数据集的区别；
- 当前标注质量限制；
- 下一阶段研究方向。

这样会使结论更有思想性。

# **六、需要进一步检查的具体技术细节**

除了上述重大问题，还有一些细节可能在正式审稿中被审稿人指出。

## **6.1 数据统计口径需要进一步统一**

论文中存在几个容易引起疑问的数字。

| 统计项                      | 数量        |
| ------------------------ | --------- |
| 大字单元格                    | 58,356    |
| 小字单元格                    | 2,188,268 |
| 两者合计                     | 2,246,624 |
| 正文 Unicode scalar values | 2,248,370 |

两者相差：

\\[ 2,248,370-2,246,624=1,746 \\]

论文第 2 页提到一个单元格可以包含多个 scalar values，因此这个差异可能是合理的。

但作者应该明确说明：

- 有多少单元格包含多个 scalar values？
- 多字符单元格总共包含多少个额外 scalar values？
- 是否所有正文 scalar values 都能关联到一个 Cell？
- 是否存在无法关联到 Cell 的字符？

这类问题不一定代表数据错误，但对于数据集论文而言，统计数字必须能够相互解释。

另外，Table 1 和 Table 2 对 Layout 的统计方式也应该更明确。

例如，53,620 / 186,645 分别代表什么层级的对象，为什么 Small-type runs 有 186,645 个，而 Small-type cells 有 2,188,268 个？建议在表格注释中解释。

## **6.2 Title Groups 与 Frame Fragments 的关系值得进一步解释**

论文报告：

- 219,032 个 Title Groups；
- 238,049 个可见框线片段。

两者数量不同，说明一个 Title Group 可能关联多个框线片段。

建议进一步报告：

- 每个 Title Group 平均关联多少个 Frame Fragments；
- 单片段 Title Group 的比例；
- 多片段 Title Group 的比例；
- 跨列 Title Group 的比例；
- 开放边界与闭合边界的比例。

这些统计可以直接体现数据集在复杂古籍排版方面的特点。

## **6.3 书名标注的语义准确性需要界定**

作者将这些对象称为 Framed Titles。

但是，框线内的文字是否全部都是书名？

是否包含：

- 篇名；
- 文献名称；
- 引文出处；
- 书籍卷次；
- 其他特殊排版文字？

建议明确 Title 的语义定义。

如果目前标注主要依据框线形态，而没有进行严格的文献学考证，那么更稳妥的方式是将其称为 Framed Text Group，并将其文献语义作为后续研究。

否则可能出现视觉标注和语义标注混淆的问题。

## **6.4 半叶、单叶与页面身份需要更加清楚**

论文的基本样本是 Half-leaf。

对于不熟悉中国古籍版式的国际读者，需要明确解释：

- Half-leaf 是一张扫描图像中的半叶，还是物理书叶的一面？
- 一个完整书叶是否对应两个 Half-leaves？
- 页面编号与原书叶码之间如何对应？
- 是否存在同一物理书叶的正反面？
- 7,738 个 Page Records 是否包含缺失页面或重复扫描？

建议在 Dataset Scope 中加入一张古籍页面结构示意图，说明 Page、Leaf、Half-leaf、Scan Image 之间的关系。

这是非常必要的，因为论文面向国际数字人文与文档分析研究者，不能假设所有读者都熟悉中国古籍版式。

## **6.5 数据来源、版权与长期可用性问题**

论文第 6 页明确说明，扫描图像与字体的版权状态尚未核实。

这一点是实际发表风险。

论文第 7 页虽然写明数据和代码可以从 KXZD Repository 获取，但参考文献 [11] 仅给出仓库名称，没有在当前稿件中提供可直接访问的完整 URL 或 DOI。

KXZD-v3.pdf



建议补充：

1. 原始扫描图像的来源机构。
2. 图像的使用授权或开放许可。
3. 字体文件的许可协议。
4. JSON 标注的许可协议。
5. 代码许可协议。
6. 数据集版本与永久标识符。
7. 数据集更新机制及版本兼容性。

尤其要注意，扫描图像的版权、字体文件的版权和作者独立制作的标注数据版权可能属于不同范畴，不能笼统处理。

如果无法获得原始扫描图像的再分发许可，可以考虑只公开：

- 标注文件；
- 图像坐标；
- 图像哈希；
- 原始图像获取指引；
- 字体和代码中具有合法分发权限的部分。

但必须确保研究者能够按照公开指引获得对应图像，否则数据集的可复现性会受到影响。

# **七、从审稿人角度提出的优先修改清单**

前面提出的问题较多，但并不是所有问题都具有相同的重要性。

我建议将修改任务划分为三个等级。

## **P0：必须解决的问题**

这些问题直接关系到论文核心贡献能否成立。

| 编号   | 修改内容                           | 重要性 |
| ---- | ------------------------------ | --- |
| P0-1 | 明确定义 One-to-One Reconstruction | 极高  |
| P0-2 | 明确标注质量等级及可信度                   | 极高  |
| P0-3 | 对代表性标注子集进行人工质量评估               | 极高  |
| P0-4 | 完整定义数据集 Annotation Ontology    | 极高  |
| P0-5 | 明确数据集覆盖范围及未标注页面情况              | 高   |
| P0-6 | 提供数据集公开地址、许可与版本信息              | 高   |

其中，P0-2 和 P0-3 尤其重要。

目前论文最大的问题不是标注数量不足，而是缺乏证据证明标注能够作为可靠的模型训练和评价依据。

## **P1：强烈建议解决的问题**

| 编号   | 修改内容                 | 价值      |
| ---- | -------------------- | ------- |
| P1-1 | 增加与现有古籍 OCR 数据集的定量对比 | 证明创新性   |
| P1-2 | 增加字符频率与长尾分布统计        | 解释数据特征  |
| P1-3 | 增加基础 OCR 或版面分析实验     | 证明可用性   |
| P1-4 | 增加页面重建实验             | 验证核心主张  |
| P1-5 | 增加训练集、验证集、测试集划分      | 支持后续研究  |
| P1-6 | 增加 PUA 字符登记信息        | 增强字符学价值 |
| P1-7 | 增加字体构建及质量评价          | 强化字体贡献  |

## **P2：建议改进的问题**

- 进一步完善图表。
- 解释所有统计数字之间的关系。
- 增加半叶结构示意图。
- 解释 Title Group 与 Frame Fragment 的关系。
- 明确字符转录、单元格和 Glyph 的概念边界。
- 精简结论。
- 补充数据集长期维护与兼容性说明。

# **八、我认为论文最值得深入挖掘的三个研究方向**

这里不再局限于一般性的审稿意见，而是从研究方向的角度，分析 KXZD 可能形成的更有影响力的学术贡献。

## **8.1 从 Character Recognition 走向 Page Reconstruction**

这是最重要的方向。

目前古籍 OCR 研究通常以识别字符为主要目标：

\\[ Image \rightarrow Text \\]

但 KXZD 实际上已经具备了向另一个方向发展的基础：

\\[ Image \leftrightarrow Structured\ Text \\]

甚至可以进一步扩展为：

\\[ Image \leftrightarrow \begin{cases} Text\\\ Layout\\\ Typography\\\ Reading\ Order\\\ Semantic\ Relations \end{cases} \\]

这意味着数据集不仅可以支持 OCR，还可以支持古籍数字版本的结构化重建。

我认为这里存在一个值得强调的学术区别：

**传统 OCR 关注识别结果是否正确，而页面重建还关注识别结果是否保留了原始文献的空间结构和排版语义。**

例如，对于一个古籍引用：

```
唐韻
```

传统 OCR 只需要输出两个字符。

但 KXZD 希望进一步保留：

- 两个字符分别位于哪里；
- 属于哪个书名框；
- 框线是否连续；
- 是否与相邻书名分离；
- 是否跨越不同文字列。

这类信息才是古籍数字化区别于普通文本数字化的核心。

因此，我建议作者在引言中进一步强化这一研究定位。

## **8.2 从 Unicode Character 走向 Historical Glyph Identity**

这是第二个具有潜在学术价值的方向。

论文已经意识到 Unicode 编码和实际字形并不完全等价。

但目前主要通过 PUA 和字体文件解决问题。

实际上，可以进一步区分三个层次：

**Character Identity**

字符身份：它是什么字？

**Historical Glyph Form**

历史字形：在特定版本中如何书写？

**Printed Glyph Instance**

印刷实例：在具体页面上如何呈现？

这三个层次不能简单地混为一谈。

例如：

- 同一个字符身份可能存在多个历史字形；
- 同一个历史字形可能在不同字体中呈现不同轮廓；
- 同一个字形在不同页面的印刷实例可能因为墨色、磨损、扫描质量而不同。

如果未来 KXZD 能够将这三个层次统一关联起来，它就不只是一个 OCR 数据集，还可能成为研究历史汉字字形演变和古籍字体数字化的基础资源。

当然，这一方向需要更严格的文字学考释和字形分类，不能仅凭视觉相似性建立字符身份。

## **8.3 从单一版本数据集走向版本对勘**

这是第三个方向，也是我认为最值得长期发展的方向。

目前 KXZD 只针对武英殿本《康熙字典》。

但是，论文第 5 页已经展示了一个非常有价值的例子：

第 349 页的某个字符，在项目记录中对应 U+E701，而在线《康熙字典》条目采用描述性占位形式。

第 362 页则展示了在线条目对原文进行校正的情况。

作者没有直接判断哪一个版本正确，而是将数字文本重新关联到原始印刷页面。

这一处理思路是正确的。

因为古籍数字化研究不应当将后世校勘文本直接替换成原始版本的转录。

未来可以建立：

\\[ Edition_A \leftrightarrow Edition_B \leftrightarrow Digital\ Transcription \\]

其中，每个版本都保留自己的：

- 原始字符；
- 字形形式；
- 页面位置；
- 阅读顺序；
- 书名框关系；
- 校勘记录。

这样就能够开展真正意义上的数字化版本对勘。

而 KXZD 当前的页面级和字符级关联标注，恰好可以成为这种研究的基础。

**我认为，这三个方向中，第一个最适合写进当前论文，第二个可以强化字体与字符编码部分，第三个则适合作为论文的长期研究展望。**

# **九、模拟正式期刊审稿意见**

如果我是该论文的外部审稿人，我会给出如下评价。

## **Reviewer Report**

**Overall Recommendation**

Major Revision

| 评价维度     | 评价      |
| -------- | ------- |
| 研究问题的重要性 | 较高      |
| 数据集潜在价值  | 较高      |
| 标注体系创新性  | 较高      |
| 技术严谨性    | 尚需加强    |
| 数据质量验证   | 不足      |
| 实验完整性    | 不足      |
| 相关工作对比   | 不足      |
| 论文表达     | 较好      |
| 当前发表成熟度  | 需要实质性修改 |

**Summary**

This paper presents a valuable dataset for the study of historical Chinese document recognition and page reconstruction. Its main strength lies in the integration of character-level localization, reading order, typographic hierarchy, and special layout relations within a unified annotation framework.

However, the current manuscript does not sufficiently establish the reliability of the annotations or demonstrate that the proposed dataset supports the claimed reconstruction tasks. In particular, the meaning of one-to-one reconstruction requires a more rigorous definition, and the distinction between machine-proposed annotations and verified ground truth should be made substantially clearer.

I recommend major revision, with particular emphasis on annotation quality assessment, ontology formalization, and empirical validation of the reconstruction capabilities.

## **9.1 可以直接提交给作者的主要审稿意见**

以下是我认为最有价值的五条审稿意见，可以直接作为正式 Reviewer Comments 使用。

**Comment 1 — Definition and scope of one-to-one reconstruction**

The central concept of one-to-one reconstruction is insufficiently formalized. The manuscript describes a correspondence between recorded occurrences in the scan and their positions in an editable setting, but the annotation ontology includes multi-scalar cells, cross-column title groups, and multiple frame fragments. These relationships do not necessarily constitute one-to-one mappings. The authors should clarify the correspondence at the glyph, cell, layout, and page levels, and explicitly define the scope of reconstruction. A formal representation of the annotation structure would substantially strengthen the conceptual foundation of the paper.

**Comment 2 — Reliability of annotations**

A major concern is the reliability of the released annotations. The manuscript states that all 6,824 pages have machine-proposed layout geometry, while only 411 pages have human-verified frame edges and all fold-column annotations remain unreviewed. These disclosures are commendably transparent, but the manuscript does not provide quantitative evidence of annotation accuracy. The authors should evaluate a representative manually verified subset and report the geometric and transcription accuracy of the major annotation layers. Annotation provenance should also be clearly distinguished from annotation correctness.

**Comment 3 — Annotation ontology and relationships**

The dataset contains a rich set of annotation objects, including pages, regions, columns, runs, cells, glyphs, title groups, frame fragments, and special marks. However, their relationships and cardinality constraints are not sufficiently formalized. The authors should provide a comprehensive ontology diagram and explain the relationships between spatial hierarchy, reading order, and semantic grouping. This is particularly important for multi-scalar cells and titles spanning multiple columns.

**Comment 4 — Empirical validation and benchmark usability**

Although the paper introduces a dataset rather than a recognition model, it makes several claims concerning layout recognition, text recognition, and page reconstruction. At least a minimal baseline evaluation would help establish the practical utility of the annotations. In particular, a reconstruction experiment would directly support the paper's central motivation. The authors should also clarify the training, validation, and test split strategy, taking potential leakage between related pages and repeated layouts into account.

**Comment 5 — Positioning against existing datasets**

The related-work section does not sufficiently establish the distinctive contribution of KXZD relative to existing historical Chinese document datasets. The authors should provide a quantitative comparison covering annotation granularity, character localization, reading order, special typographic relations, rare-character representation, and reconstruction capabilities. The key contribution should be articulated in terms of the integration of these annotation layers rather than dataset size alone.

# **十、最终审稿判断：这篇论文最应该如何修改？**

我最后想强调一个判断：

**这篇论文不应该为了增加实验而变成一篇普通的 OCR 模型论文，也不应该为了展示数据量而变成一篇简单的数据集介绍论文。**

它真正有潜力的定位是：

> A structured, page-linked dataset for the reconstruction and analysis of historical Chinese printed documents.

也就是：一个面向历史中文印刷文献重建与分析的结构化、页面关联数据集。

我建议作者围绕这个定位重新组织论文。

## **建议的论文结构**

| 章节                                        | 建议重点                   | 修改程度  |
| ----------------------------------------- | ---------------------- | ----- |
| 1 Introduction                            | 从 OCR 转向文献页面重建的研究动机    | 重点修改  |
| 2 Related Work                            | 与现有数据集、PAGE XML、TEI 对比 | 扩充    |
| 3 Dataset and Annotation Ontology         | 数据模型、实体关系、标注规范         | 重点扩充  |
| 4 Annotation Quality                      | 标注流程、人工审核、误差评估         | 新增    |
| 5 Dataset Statistics                      | 数据规模、字符分布、版式分布         | 扩充    |
| 6 Character and Font Resources            | Unicode、PUA、字体资源       | 保留并深化 |
| 7 Reconstruction and Baseline Experiments | 页面重建与基础模型验证            | 新增    |
| 8 Data Availability and Limitations       | 许可、版本、数据划分、限制          | 扩充    |
| 9 Conclusion                              | 学术贡献与未来研究方向            | 精简    |

## **最值得投入精力的修改**

如果资源有限，我建议按以下顺序推进：

第一优先级

**证明数据可信**

对 411 页人工处理页面及其他代表性页面进行系统抽样审核，建立可量化的标注质量报告。特别是字符、单元格、阅读顺序和书名框关系。

第二优先级

**证明数据独特**

通过与已有数据集的对比，明确 KXZD 在字符定位、复杂排版关系、特殊标记和页面重建方面的独特性。

第三优先级

**证明数据有用**

增加一个端到端页面重建示例和至少一组基础识别实验，验证数据集的实际用途。

第四优先级

**完善学术表达**

形式化 Annotation Ontology，统一统计口径，明确数据许可和数据集覆盖范围。

## **最后的综合评价**

我认为，这份稿件最有价值的地方，不是 7000 多张页面、200 多万个小字单元格，也不是 48,656 个 Unicode 汉字。

真正有价值的是作者已经开始尝试建立一种新的古籍数字化数据组织方式：

**以原始印刷页面为中心，将字符身份、物理位置、排版结构、阅读顺序和文献关系组织成一个可追溯的整体。**

这比单纯增加 OCR 训练样本更有长期研究价值。

但也正因为研究目标比较高，论文需要承担更高的论证责任。

目前最明显的缺口是：作者证明了自己建立了一个内容丰富的标注体系，却还没有充分证明这个体系的准确性、完整性和可复现性。

尤其要避免一个逻辑跳跃：

\\[ \text{丰富的标注} \not\Rightarrow \text{可靠的 Ground Truth} \not\Rightarrow \text{有效的自动重建能力} \\]

这三个命题必须分别建立证据。

**我的最终建议是：保留现有研究方向和核心数据资源，不必推倒重来，但必须把标注质量验证和重建能力论证提升为论文的核心内容。**

如果能够完成这些修改，KXZD 就有机会从一个具有实用价值的《康熙字典》数字化项目，提升为一个具有更广泛学术意义的历史中文文献结构化数据集。

这才是我认为这篇论文最值得追求的发表价值。