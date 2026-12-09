# 委托方跑过的模型输出

这些文件是委托方提供的原始 JSON，按字节放进仓库。合成评论，没有客户数据。金标没有按这些输出改写。

| 文件 | 提示词 | 模型 | 范围 |
|---|---|---|---|
| `extract-gemini-4-neon-h01-h20.json` | extract-v0.1 | Gemini 4 Neon | 合成难例 H01-H20 的抽取 |
| `extract-claude-sonnet-5.5-h01-h20.json` | extract-v0.1 | Claude Sonnet 5.5 | 合成难例 H01-H20 的抽取 |
| `verify-gemini-neon-h15-h16-h20.json` | verify-v0.1 | Gemini Neon | H15、H16、H20 的复核 |
| `verify-claude-authoritative-t58-h15-h16-h20.json` | verify-v0.1 | 权威 Claude 复核（t58） | H15、H16、H20 的复核 |

权威 Claude 复核是委托方指定采用的那一版。H15「快递太慢」的 consequences 在这一版里是 `["none"]`。

两份抽取各 20 条。两份复核各 3 条，而且只返回被复核的观点，不是整条评论的全部观点。没有覆盖 `annotation_sheet.csv` 的其余行。

对照数字由 `python3 eval/run_eval.py` 从这些文件和 `gold_adjudicated` 算出，写在 `eval/results.md` 的「有范围的对照」。
