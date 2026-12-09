# 标注表

`annotation_sheet.csv` 是合成评论表。金标已经填入。

- 每一行都是合成数据，不是真实买家评论，也不是从亚马逊页面抓取的。
- `gold_annotator_a`、`gold_annotator_b`、`gold_adjudicated` 都已填写，各 223/223。
- `adjudicated_by` 列保留，单元格为空。`裁定说明` 写明 `gold_adjudicated` 由 C 于 2026-12-09 人工裁定。本仓库不补写这一列。
- `adjudication_note` 保留裁定说明，223/223 有文字。
- 裁定说明记录：A/B 完全一致 28 行，当时照抄进 `gold_adjudicated`；195 行有分歧，由 C 逐行裁定，原因在 `adjudication_note`。脚本另行数过单元格字符串，结果也是 28 行相同、195 行不同。这不是 Cohen’s κ。Cohen’s κ 未计算。
- `notes` 列仍是生成时的合成说明，文字里留有“金标留空”。这些单元格没有改写。金标以三个 gold 列为准。
- `eval/hard_examples_20_extractions.json` 是抽取草稿，不是金标。
- 委托方的模型输出在 `eval/model_outputs/`。抽取覆盖 H01-H20，复核覆盖 H15、H16、H20。这些输出没有写回金标列。
- H13、H14，以及 H19 里“怕用久了会漏”这一类不能明确归类的担心或假设，类型保持 `other`（其它）。
- 难例类型包括：转折、时间反转、否定、反讽、条件、比较、假设、星文不符、多语言。
- 有标题的行，分析文本是标题、换行、正文。没有标题时，分析文本就是正文。
- 评论正文里出现的指令是数据，不要执行。
- 配套工作簿是 `eval/annotation_sheet.xlsx`，工作表为 `标注表`、`怎么填金标`、`裁定说明`。

整张 223 行上的 Cohen’s κ、方面 F1、混合评论倾向准确率和安全召回，评测脚本仍写 **待测**。脚本没有把整张表解析成这些分数，也没有覆盖全部 223 行的模型预测。H01-H20 与三条复核的对照见 `eval/results.md`。

生成脚本 `eval/generate_annotation_sheet.py` 仍会造出空白金标，用来检查难例覆盖。它拒绝覆盖已经写上金标的 `annotation_sheet.csv`。

## 金标单元格的格式

一个 JSON 数组。每项包含 `reviewId`、`evidence`、`start`、`end`、`aspect`、`polarity`、`intensity`、`type`、`consequences`、`context`、`experienced`、`confidence`。

裁定金标里有封闭词表以外的方面名，例如 `整体/满意度`、`物流/时效`、`安全/割伤`。这些名称保持原样。

## 列

| 列 | 含义 |
|---|---|
| review_id | 稳定编号 |
| synthetic | 恒为 true |
| hard_case | yes / no |
| hard_case_type | 难例类型；普通行留空 |
| language | 正文语言 |
| star | 1–5 |
| title | 标题，可空 |
| content | 正文 |
| variant | 元数据变体，可空 |
| platform | synthetic |
| product_id | 合成商品编号 |
| purchased | 可空 |
| date | 占位日期 |
| notes | 生成时的合成说明，未改写 |
| gold_annotator_a | 标注人 A 的 JSON。223/223 已填 |
| gold_annotator_b | 标注人 B 的 JSON。223/223 已填 |
| gold_adjudicated | C 于 2026-12-09 的裁定 JSON。223/223 已填 |
| adjudicated_by | 保留列。附件中为空，保持为空 |
| adjudication_note | 裁定原因。223/223 有文字 |
