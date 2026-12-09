# 评测结果

由 `python3 eval/run_eval.py` 生成。没有调用模型。

关键词规则只作为对照基线，不会处理否定。观点级方法才是本仓库的分析单位。

已测试模型：尚未测试 / not tested

需要人工金标的指标，在金标列为空时写 **待测**。下表没有编造分数。

| 方法 | 指标 | 目标 | 实测 | 说明 |
|---|---|---|---|---|
| stars only | 相对金标的整条倾向准确率 | — | 待测 | 金标列为空，未计算。 |
| keywords | 方面 F1 | ≥ 0.80 | 待测 | 关键词规则只是对照基线，不做否定处理。金标列为空，未计算。 |
| keywords | 混合评论的倾向准确率 | ≥ 0.85 | 待测 | 金标列为空，未计算。 |
| opinion-level AI | 证据可在原文中找到 | 100% | 33/33 | 只检查 20 条抽取草稿的偏移。不是模型测试，也不是人工金标。标注表上没有观点预测。 |
| opinion-level AI | 标注表上的模型运行 | — | 待测 | 未配置模型。提示词状态：尚未测试 / not tested。无密钥回放缓存不覆盖这张标注表。 |
| opinion-level AI | 人工标注一致性（Cohen’s κ） | ≥ 0.70 | 待测 | 需要两名标注者。金标列为空，未计算。 |
| opinion-level AI | 方面识别 F1 | ≥ 0.80 | 待测 | 金标列为空，未计算。 |
| opinion-level AI | 混合评论的倾向准确率 | ≥ 0.85 | 待测 | 金标列为空，未计算。 |
| opinion-level AI | 安全问题召回率 | ≥ 0.95 | 待测 | 金标列为空，未计算。 |

## 运行计数

这些是脚本实际数出来的数量，不是质量分。

- 标注表行数：223
- 难例行数：164
- 难例占比：0.7354
- 已填写的金标单元格：0
- 星级基线标签计数：{"positive": 90, "neutral": 44, "negative": 89}
- 关键词命中条数：77
- 关键词在“不漏 / doesn't leak”一类句子上仍命中漏水：13
- 观点级模型调用次数：0

## 三种方法对照的一条样例

- review_id：H05
- 正文：盖子完全不漏水。
- 只看星级：positive（整条一个标签，没有方面）
- 关键词基线：[{"aspect": "结构/密封", "polarity": "negative", "keyword": "漏", "negation_handled": false}]
- 观点级 AI：待测

## 草稿偏移检查

数据集：eval/hard_examples_20_extractions.json
范围：draft extraction offsets, not a model test and not human gold
通过/检查：33/33
