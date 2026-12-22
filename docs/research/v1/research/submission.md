# arXiv 投稿信息建议

**Title**  
KXZD: Linking Text, Type, and Page Layout in the Wuyingdian Kangxi Dictionary

**Author**  
Jiao Wenjun (Independent Researcher)

**Contact**  
jwjzczy@163.com

**Suggested primary category**  
cs.CV (Computer Vision and Pattern Recognition)

**Comments**  
11 pages, 4 figures, 6 tables. Dataset v0.0.1 at https://github.com/jiaowenjun/kxzd-dataset/releases/tag/v0.0.1

**Abstract**

A printed dictionary can stack three characters in a single circled cell or split one citation across two columns. A correct text string leaves both decisions unresolved. We present KXZD v0.0.1, a corpus of 6,772 pages from the Wuyingdian edition of the Kangxi Dictionary. It links 2,245,352 glyph records to 2,299,005 occupied or explicitly blank cells, reading order, inline marks, scan coordinates and a typesetting grid. The first-pass transcriptions contain 48,958 distinct code points. Only 297 account for 65.11% of occurrences. We audit these links and test two uses. Sorting by vertical lane preserves 92.77% of adjacent pairs but reproduces only 5.21% of complete page orders. Splitting lanes at full-width glyphs recovers every stored order given the logical grid. On 4,259 large-type crops from the original scans of a held-out section, matching against a specialized font raises top-1 agreement from 60.60% to 87.56% relative to Song templates over the same 47,004 candidates. Both miss all 413 circled examples. These diagnostics use supplied geometry and edition-derived resources. Most geometry is machine-proposed, and independent transcription accuracy remains unmeasured.

## 投稿前核对

- LaTeX 源码包的根文件是 main.tex，参考文献采用内嵌列表。上传源码包后查看 arXiv 的在线编译预览。按 [arXiv 的 TeX 说明](https://info.arxiv.org/help/submit_tex.html) 核对提交项目。
- 请作者确认署名、图版和字体样张的使用权限，以及稿件许可。高清图计划另行发布，当前下载链接只包含预览图和标注。论文未宣称已获得整套图像或字体的再分发许可。
- 正文采用项目的“武英殿本”归属。若已明确馆藏、书目号和印次，建议在第 3 节补全并按授权方要求署名。若高清图、复现代码有永久链接，应补入文末数据声明。
- 人工初校和机器字格投影均有误差可能，文中没有独立复校误差率。本文披露了生成式 AI 辅助检索、起草、代码和图表制作。投稿前由作者核实引文、数据和结论。
