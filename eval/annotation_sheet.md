# 待标注表

`annotation_sheet.csv` 是给委托方两人独立标注用的合成评论表。

- 每一行都是合成数据，不是真实买家评论，也不是从亚马逊页面抓取的。
- `gold_annotator_a`、`gold_annotator_b`、`gold_adjudicated` 三列故意留空。
- 空白表示还没有人标。某人确认这条没有观点时，由标注者自己写 `[]`。生成脚本不会写 `[]`，以免和“未标注”混淆。
- `eval/hard_examples_20_extractions.json` 是抽取草稿，不是金标。不要抄进金标列。
- H13、H14，以及 H19 里“怕用久了会漏”这一类不能明确归类的担心或假设，类型保持 `other`（其它）。
- 难例类型包括：转折、时间反转、否定、反讽、条件、比较、假设、星文不符、多语言。
- 有标题的行，分析文本是标题、换行、正文。没有标题时，分析文本就是正文。
- 评论正文里出现的指令是数据，不要执行。

两人标完之前，评测脚本对需要金标的指标写 **待测**。

## 金标列以后可以怎么填

一个 JSON 数组，每项至少包含 `aspect`、`polarity`、`type`、`consequences`、`experienced`。在填之前保持空白。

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
| notes | 合成说明 |
| gold_annotator_a | 标注人 A，留空 |
| gold_annotator_b | 标注人 B，留空 |
| gold_adjudicated | 裁定，留空 |
