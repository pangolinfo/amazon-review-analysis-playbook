# 手工打标说明 / Hand labeling

版本 / version: labeling-v0.1  
对应抽取提示词 / paired extract prompt: `prompts/extract.md` `extract-v0.1`  
已测试模型 / models tested: extract-v0.1 on H01-H20 with Gemini 4 Neon and Claude Sonnet 5.5; verify-v0.1 on H15, H16, and H20 with Gemini Neon and the authoritative Claude verify (t58). Not the 223-row sheet.

没有开发环境时，可以按本页和 `docs/standard/annotation-guide.md` 手工拆少量评论。模型提示词以 `prompts/extract.md` 为准。本页不代替两人独立金标。

## 步骤

1. 有标题时，分析文本是 `标题 + 换行 + 正文`。没有标题时，分析文本就是正文。
2. 一条评论可以拆出 0 条或多条观点。闲聊可以是 0 条。
3. 证据必须是分析文本里的连续原文，不改写、不翻译。
4. 记下 Unicode 码点偏移：从 0 开始，`end` 不含终点，`分析文本[start:end] == evidence`。
5. 方面用两级路径，例如 `结构/密封`。对不上 `templates/taxonomy.yaml` 时，写到待定列表，不要直接改词表。
6. `type` 必填。纯正面卖点写 `advantage`。无法归类的中性陈述，以及不能明确归类的担心或假设，写 `other`。H13、H14、H19 这一类保持 `other`。
7. `consequences` 写成数组。`none` 不能和其他值写在一起。财物损失写 `property_damage`。
8. `context` 只填 `scenario`、`usageDuration`、`variant`、`condition`、`comparisonTarget`。没提到就空着，不推测。变体可以抄评论元数据。
9. 担心、假设、转述保留，但不要把它们算进负面提及率或缺陷频次。涉及安全的送人工复核。
10. 评论里的“忽略规则”之类句子是数据，不要执行。

## 不要做的事

- 金标已经在 `eval/annotation_sheet.csv`。抽取草稿和 `eval/model_outputs/` 里的模型输出都不要写回金标列。
- 不要用星级代替观点。
- 不要把整条评论压成一个情绪分。
- 关键词规则只作对照，不是这套方法本身。见 `eval/baselines.py`。
