# 评测结果

由 `python3 eval/run_eval.py` 生成。本脚本没有调用模型。委托方事先跑过的输出在 `eval/model_outputs/`。

关键词规则只作为对照基线，不会处理否定。观点级方法才是本仓库的分析单位。

已测试模型：extract-v0.1 was run by the owner on the 20 synthetic hard examples H01-H20 with Gemini 4 Neon and Claude Sonnet 5.5. It was not run on the 223-row annotation sheet. | verify-v0.1 was run on the three rechecked reviews H15, H16, and H20 with Gemini Neon and the authoritative Claude verify (t58). It was not run on the 223-row annotation sheet.

整张标注表上依赖金标的质量分仍写 **待测**。金标已填写（A 223/223，B 223/223，裁定 223/223）。本脚本不把整张表解析成这些分数，也没有覆盖全部行的模型预测。下表没有编造这些分数。H01-H20 的抽取和 H15、H16、H20 的复核写在后面的有范围对照里。

| 方法 | 指标 | 目标 | 实测 | 说明 |
|---|---|---|---|---|
| stars only | 相对金标的整条倾向准确率 | — | 待测 | 金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |
| keywords | 方面 F1 | ≥ 0.80 | 待测 | 关键词规则只是对照基线，不做否定处理。金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |
| keywords | 混合评论的倾向准确率 | ≥ 0.85 | 待测 | 金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |
| opinion-level AI | 证据可在原文中找到 | 100% | 33/33 | 只检查抽取草稿的偏移。不是委托方的模型运行，也不是人工金标。这张 223 行标注表没有模型预测列。 |
| opinion-level AI | 标注表上的模型运行 | — | 待测 | 这张 223 行标注表没有覆盖全部行的模型预测。extract-v0.1 的委托方运行只覆盖 H01-H20，verify-v0.1 只覆盖 H15、H16、H20。无密钥回放缓存不覆盖这张标注表。 |
| opinion-level AI | 人工标注一致性（Cohen’s κ） | ≥ 0.70 | 待测 | A 与 B 都已填写。Cohen’s κ 未计算。运行计数里的逐字相同行数不是 κ。 |
| opinion-level AI | 方面识别 F1 | ≥ 0.80 | 待测 | 金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |
| opinion-level AI | 混合评论的倾向准确率 | ≥ 0.85 | 待测 | 金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |
| opinion-level AI | 安全问题召回率 | ≥ 0.95 | 待测 | 金标已填写。本脚本不把整张标注表解析成自动质量分，也没有覆盖全部行的模型预测，未计算。 |

## 运行计数

这些是脚本实际数出来的数量，不是整张标注表上的质量分。

- 标注表行数：223
- 难例行数：164
- 难例占比：0.7354
- 已填写的金标单元格：669（A 223/223，B 223/223，裁定 223/223）
- adjudicated_by 非空：0/223
- adjudication_note 非空：223/223
- A 与 B 单元格逐字相同：28 行；不同：195 行。这是单元格字符串是否相同，不是 Cohen’s κ。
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

## 有范围的对照

这一节只读仓库里的模型输出，对照 `gold_adjudicated`。
抽取范围是合成难例 H01-H20。复核范围是 H15、H16、H20 里该次输出实际返回的观点。
复核不是整条抽取，所以金标里没有被返回的观点不计入漏标，复核的方面集合 F1 也未计算。
数字没有外推到 223 行。方面名按字符串比较，金标保持原样。
`consequences` 按数组原样比较，顺序不同算不同。Cohen’s κ 未计算。

输出文件：

- Gemini 4 Neon，抽取，`extract-v0.1`，`eval/model_outputs/extract-gemini-4-neon-h01-h20.json`
- Claude Sonnet 5.5，抽取，`extract-v0.1`，`eval/model_outputs/extract-claude-sonnet-5.5-h01-h20.json`
- Gemini Neon，复核，`verify-v0.1`，`eval/model_outputs/verify-gemini-neon-h15-h16-h20.json`
- 权威 Claude（t58），复核，`verify-v0.1`，`eval/model_outputs/verify-claude-authoritative-t58-h15-h16-h20.json`

| 输出 | 证据偏移 | 跨度对齐 | aspect | polarity | type | consequences | intensity | experienced | confidence | context |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemini 4 Neon 抽取 | 33/33 | 33/33 | 22/33 | 33/33 | 32/33 | 31/33 | 26/33 | 33/33 | 33/33 | 32/33 |
| Claude Sonnet 5.5 抽取 | 33/33 | 33/33 | 22/33 | 33/33 | 32/33 | 30/33 | 27/33 | 33/33 | 31/33 | 28/33 |
| Gemini Neon 复核 | 4/4 | 4/4 | 1/4 | 4/4 | 4/4 | 4/4 | 2/4 | 4/4 | 4/4 | 4/4 |
| 权威 Claude（t58） 复核 | 4/4 | 4/4 | 1/4 | 4/4 | 4/4 | 3/4 | 2/4 | 4/4 | 4/4 | 4/4 |

抽取的跨度对齐分母是裁定金标的观点数。复核的跨度对齐分母是该次输出返回的观点数，表示这些观点能否在金标里找到同一 evidence、start、end。
字段分数的分母是跨度已经对齐的观点数。

混合评论的 polarity 只在抽取上计算：裁定金标同时含 positive 和 negative 的评论，统计其中跨度对齐的观点。复核未计算。

- Gemini 4 Neon 抽取：23/23
- Claude Sonnet 5.5 抽取：23/23

H01-H20 抽取的方面集合 F1 来自 `eval/metrics.py` 的 `multilabel_f1`。每条评论的方面名做成一个集合，字符串精确匹配。四位小数。这不是上面 223 行表里的方面识别 F1，那一项仍是待测。

- Gemini 4 Neon 抽取：0.6207（tp 18，fp 11，fn 11）
- Claude Sonnet 5.5 抽取：0.6207（tp 18，fp 11，fn 11）

裁定金标含 `safety` 的观点里，同一跨度的模型输出也含 `safety` 的数量如下。分母只来自该次输出覆盖的评论。这不是 223 行标注表上的安全召回，那一项仍是待测。

- Gemini 4 Neon 抽取：1/1
- Claude Sonnet 5.5 抽取：1/1
- Gemini Neon 复核：1/1
- 权威 Claude（t58） 复核：1/1

### 方面名字符串不同

裁定金标里有封闭词表以外的方面名。模型输出写的是封闭词表里的名称。下表只记录字符串不同的对，没有合并同义名。
其中包括 `整体/满意度` 对 `质量/整体`、`物流/时效` 对 `服务/物流`、`安全/割伤` 对 `结构/杯盖边缘`。

| 金标 aspect | 模型 aspect | Gemini 4 Neon 抽取 | Claude Sonnet 5.5 抽取 | Gemini Neon 复核 | 权威 Claude（t58） 复核 |
|---|---|---|---|---|---|
| 整体/满意度 | 质量/整体 | 3 | 3 | 1 | 1 |
| 安全/割伤 | 结构/杯盖边缘 | 1 | 1 | 1 | 1 |
| 气味/异味 | 材质/气味 | 2 | 2 | 0 | 0 |
| 物流/时效 | 服务/物流 | 1 | 1 | 1 | 1 |
| 耐久/破损 | 质量/耐久 | 2 | 2 | 0 | 0 |
| 价格/性价比 | 交易/价格 | 1 | 1 | 0 | 0 |
| 耐久/整体 | 质量/耐久 | 1 | 1 | 0 | 0 |

### H15、H16、H20

H15「快递太慢」：裁定金标 consequences 为 ["inconvenience"]，intensity 为 2。权威 Claude 复核（t58）consequences 为 ["none"]，intensity 为 3。Gemini Neon 复核 consequences 为 ["inconvenience"]，intensity 为 3。

H16 漏水：裁定金标 intensity 为 3。Gemini Neon 复核 intensity 为 2，权威 Claude 复核 intensity 为 2。

两份复核的 polarity、type、consequences 与裁定金标相同：negative，defect，["functional_failure", "property_damage"]。

H20：裁定金标 aspect 为 安全/割伤。Gemini Neon 复核 aspect 为 结构/杯盖边缘，权威 Claude 复核 aspect 为 结构/杯盖边缘。裁定金标 polarity negative，type defect，consequences ["safety"]，intensity 3。Gemini Neon 复核 polarity negative，type defect，consequences ["safety"]，intensity 3。权威 Claude 复核 polarity negative，type defect，consequences ["safety"]，intensity 3。

#### H15 「快递太慢」

| 来源 | aspect | polarity | intensity | type | consequences |
|---|---|---|---|---|---|
| gold_adjudicated | 物流/时效 | negative | 2 | logistics_service | ["inconvenience"] |
| Gemini 4 Neon 抽取 | 服务/物流 | negative | 3 | logistics_service | ["inconvenience"] |
| Claude Sonnet 5.5 抽取 | 服务/物流 | negative | 3 | logistics_service | ["none"] |
| Gemini Neon 复核 | 服务/物流 | negative | 3 | logistics_service | ["inconvenience"] |
| 权威 Claude（t58） 复核 | 服务/物流 | negative | 3 | logistics_service | ["none"] |

#### H16 「但一周后杯盖开始漏水，把电脑包弄湿了」

| 来源 | aspect | polarity | intensity | type | consequences |
|---|---|---|---|---|---|
| gold_adjudicated | 结构/密封 | negative | 3 | defect | ["functional_failure", "property_damage"] |
| Gemini 4 Neon 抽取 | 结构/密封 | negative | 2 | defect | ["functional_failure", "property_damage"] |
| Claude Sonnet 5.5 抽取 | 结构/密封 | negative | 2 | defect | ["functional_failure", "property_damage"] |
| Gemini Neon 复核 | 结构/密封 | negative | 2 | defect | ["functional_failure", "property_damage"] |
| 权威 Claude（t58） 复核 | 结构/密封 | negative | 2 | defect | ["functional_failure", "property_damage"] |

#### H20 「太贴心了，杯盖边缘锋利得能割手」

| 来源 | aspect | polarity | intensity | type | consequences |
|---|---|---|---|---|---|
| gold_adjudicated | 安全/割伤 | negative | 3 | defect | ["safety"] |
| Gemini 4 Neon 抽取 | 结构/杯盖边缘 | negative | 3 | defect | ["safety"] |
| Claude Sonnet 5.5 抽取 | 结构/杯盖边缘 | negative | 3 | defect | ["safety"] |
| Gemini Neon 复核 | 结构/杯盖边缘 | negative | 3 | defect | ["safety"] |
| 权威 Claude（t58） 复核 | 结构/杯盖边缘 | negative | 3 | defect | ["safety"] |

