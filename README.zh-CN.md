# 电商评论分析：别让星级替用户说话

![一条四星评论里同时有好评和差评，需要拆开识别](assets/hero-v2-zh.png)

用 AI 把每条评论拆成独立观点，附原文证据，再转成选品、迭代和产品开发决策。

[English](README.md) | **简体中文** | [日本語](README.ja.md) | [Deutsch](README.de.md)

[使用方法](#使用方法) | [方法论](#方法论) | [质量标准](#质量标准) | [数据源](#数据源)

## 你是不是也遇到过这些问题

| 常见做法 | 出了什么问题 | 决策后果 |
|---|---|---|
| 只看 1–2 星 | 4–5 星里的抱怨被漏掉 | 漏掉早期缺陷 |
| 给整条评论打一个情绪分 | 好评和差评互相抵消，变成“中性” | 卖点和缺陷都看不见 |
| 词云、关键词计数 | “不漏水”和“漏水”都算“漏水” | 问题被高估或误判 |
| 把物流、客服混进产品问题 | 归因错误 | 改了不该改的地方 |
| 直接让大模型总结 | 无法核对，可能遗漏或编造 | 结论不敢用 |
| 只按提及次数排序 | 低频安全问题排在后面 | 风险被忽略 |
| 分析一次就结束 | 不知道改款后是否有效 | 迭代没有闭环 |

## 一个例子

★★★★☆ “保温很棒，颜色也喜欢。但一周后杯盖开始漏水，把电脑包弄湿了。”

按星级看，这是好评。按观点看：

| 原文证据 | 方面 | 倾向 | 类型 | 后果 | 对应动作 |
|---|---|---|---|---|---|
| 保温很棒 | 保温 | 正面 | 优势 | 无 | 保留并写进卖点 |
| 颜色也喜欢 | 外观 | 正面 | 优势 | 无 | 保留 |
| 但一周后杯盖开始漏水，把电脑包弄湿了。 | 密封 | 负面 | 缺陷 | 功能失效、财物损失 | 排查密封件与耐久测试 |

## 我们的方案

```mermaid
flowchart LR
A[评论] --> B[清洗去重] --> C[AI 拆观点单元] --> D{证据校验}
D -->|通过| E[归类到方面词表]
D -->|不通过或低置信| H[复核队列]
H --> E
E --> F[聚合评分] --> G[选品 / 迭代 / PRD] --> I[改款后监控] --> A
```

## 优势与差异

| 维度 | 只看星级或整条情绪 | 本仓库 |
|---|---|---|
| 分析单位 | 一条评论 | 一个观点 |
| 混合褒贬 | 容易被抵消 | 分别记录，不做平均 |
| 可核查性 | 只有分数 | 每个结论可回到原文和 reviewId |
| 质量 | 很少说明 | 公开标注规范与评测脚本 |
| 输出 | 情绪报表 | 痛点排序、选品判断表、PRD |
| 数据 | 绑定单一来源 | 自带 CSV 或 API |

不少商业工具也做方面级分析。本仓库的重点是规则公开、结果可复核、能换成你自己的品类和模型。

## 方法论

### 1. 观点单元

每个观点记录以下字段：

| 字段 | 取值 |
|---|---|
| evidence | 原文连续片段，不改写 |
| start / end | 证据在分析文本中的位置。从 0 开始，end 不含终点，按 Unicode 码点 |
| aspect | 两级方面，如 结构/密封 |
| polarity | 正面、负面、中性、不确定 |
| intensity | 1–3，表示观点强度，不是严重度 |
| type | 优势、缺陷、未满足需求、预期不符、物流服务、建议、其他。必填，不允许空值。纯正面卖点记“优势”，无法归类的中性陈述记“其他”。担心或假设里尚未发生的问题，如果不能明确归入上面各类，也记“其他” |
| consequences | 数组。可选：无、不便、功能失效、退货、财物损失、安全。“无”不能与其他值并存 |
| context | 固定为 scenario、usageDuration、variant、condition、comparisonTarget。未提及填 null，不推测。variant 可取自评论元数据 |
| experienced | 亲身经历、担心或假设、转述 |
| confidence | 高、中、低 |

评论的统一数据结构另有可选字段 `variant`，存放来源元数据里的变体。

### 2. 难例判定规则

| 类型 | 例子 | 处理 |
|---|---|---|
| 转折 | 好看但很重 | 拆成两个观点。真诚夸奖加抱怨也拆两条 |
| 时间反转 | 起初很好，一个月后坏了 | 记录时间，耐久单列 |
| 否定 | 完全不漏水 | 密封记为正面 |
| 反讽 | 真棒，两天就断了 | 记一条负面。无法判断是否反讽时，标低置信并进复核队列 |
| 条件 | 冷水没事，热水就漏 | 记录触发条件 |
| 比较 | 比上一个牌子轻 | 记录比较对象 |
| 假设 | 担心以后会掉漆 | 保留，但不计入负面提及率和缺陷频次。涉及安全的进人工复核 |
| 星文不符 | 一星：杯子好，快递太慢 | 产品正面，物流负面 |
| 多语言 | 韩语原文 | 保留原文证据，另存译文 |

同句中已发生的现象，单独记为亲身经历。

### 3. 聚合规则

- 每个方面分别报告正面提及率和负面提及率，不相减。
- 同一评论对同一方面的同向观点只计一次。
- 统计包含全部星级。如果按星级抽样，必须按真实星级分布加权。
- 担心、假设、转述保留为观点，但不计入负面提及率和缺陷频次。
- 样本少的结论标记“证据不足”。

### 4. 痛点优先级

P = 100 × (0.4F + 0.3S/5 + 0.2G + 0.1E/5)

F 为该痛点负面提及率除以本次最高值。S 为严重度 1–5。G 为存在同一痛点的竞品占比。E 为改造容易度 1–5。权重可调。安全问题单独升级处理，不受排名影响。

严重度 S 的默认算法：

| 后果 | 分值 |
|---|---|
| 无 | 1 |
| 不便 | 2 |
| 功能失效 | 3 |
| 退货 | 4 |
| 财物损失 | 4 |
| 安全 | 5 |

一条观点的 S 默认取该观点后果中的最高分。痛点级 S 取该痛点下已核实的亲身经历中的最高值，同时报告出现次数。这组分值可以按品类配置。

### 5. 从结论到动作

| 场景 | 判断 |
|---|---|
| 选品 | 多个竞品都有、后果严重、供应链能解决，才算机会 |
| 迭代 | 自家独有且近期上升的问题优先 |
| 产品开发 | 每条需求写明证据、验收测试、成本影响 |
| Listing | 预期不符类问题先改描述 |

评论之外，还要核对需求量、利润、合规与专利。

## 质量标准

以下是整套评测集的发布门槛。表里的实测保持待测。`eval/run_eval.py` 不把这 223 行算成 Cohen’s κ、方面 F1、混合评论倾向准确率或安全召回，也没有覆盖每一行的模型预测。

| 指标 | 目标 | 实测 |
|---|---|---|
| 证据可在原文中找到 | 100% | 待测 |
| 人工标注一致性（Cohen’s κ） | ≥ 0.70 | 待测 |
| 方面识别 F1 | ≥ 0.80 | 待测 |
| 混合评论的倾向准确率 | ≥ 0.85 | 待测 |
| 安全问题召回率 | ≥ 0.95 | 待测 |

标注表有 223 条合成评论。标注人 A、标注人 B 和裁定金标都是 223/223。难例不少于一半。Cohen’s κ 没有计算。委托方用 Gemini 4 Neon 和 Claude Sonnet 5.5 在 H01-H20 上运行了 extract-v0.1，并用 Gemini Neon 和权威 Claude 复核（t58）在 H15、H16、H20 上运行了 verify-v0.1。这两条提示词都没有在整张 223 行标注表上运行。`eval/results.md` 里另有一节，只对照这次抽取和这三条复核。

## 使用方法

按你要做的事选一条：回放样例、分析自己的 CSV，或手工打标。模型跑过的难例和整表待测状态在[质量标准](#质量标准)。

命令仍是 `python -m playbook`。`playbook` 是现在的 Python 包名。

### 样例演示：不需要 API Key

在仓库根目录安装后运行。这条命令回放已经缓存的结果，不调用模型，也不读密钥。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m playbook demo
```

`python -m playbook demo` 读取 `samples/reviews.csv` 和 `samples/replay_cache.json`。报告第一行是 **REPLAY / 回放**，并写明这是样例数据上的缓存结果回放，没有调用模型。模型调用次数是 0，令牌用量记为未记录。竞品占比 G 和改造容易度 E 没提供时，痛点优先级 P 写 **待测**。

### 分析自己的评论 CSV

CSV 放在本机，列与 `samples/reviews.csv` 一致：

`platform`、`productId`、`reviewId`、`star`、`date`、`title`、`content`、`purchased`、`variant`

表头里必须有 `platform`、`productId`、`reviewId`、`content`，前三个不能空。`star` 写 1 到 5，没有就留空。`date`、`title`、`purchased`、`variant` 也可以留空。`purchased` 写成 `true`、`yes`、`1` 表示已购买，`false`、`no`、`0` 表示未购买；别的写法会当成没有这项信息。只接受本地路径，不抓取亚马逊 HTML。

在仓库根目录把 `.env.example` 复制为 `.env`，配置云端或本地的 OpenAI 兼容模型：

- `PLAYBOOK_API_KEY`
- `PLAYBOOK_API_BASE`
- `PLAYBOOK_MODEL_EXTRACT`
- `PLAYBOOK_MODEL_VERIFY`

至少要填前三项，否则分析不会启动。`PLAYBOOK_MODEL_VERIFY` 留空时，复核用抽取模型。程序读取仓库根目录的 `.env`；同名变量如果已经在环境里，以环境里的为准。密钥只放环境变量，不要写进代码，也不要提交 `.env`。

`.env.example` 里的美元上限和令牌上限可以不填。这份示例不写单价。只填了 `PLAYBOOK_COST_CAP_USD`、没填单价时，程序会拒绝启动，不会猜一个价格。

```bash
python -m playbook analyze --csv path/to/reviews.csv
```

`--category` 可以不写，默认是 `drinkware_tumbler`，也是 `templates/taxonomy.yaml` 里目前唯一的品类。报告开头是 **LIVE / 实时分析**，表示这次调用了配置好的模型。

### 没有开发能力

按 `templates/labeling_prompt.md` 的手工打标说明拆评论，用 `templates/scoring_sheet.md` 的评分表算优先级。处理少量评论时，这两份就够，不必安装，也不必跑上面的命令。

### 要跑测试和评测脚本时

上面三条都不依赖测试。需要在本机核对时再装开发依赖：

```bash
python -m pip install -e ".[dev]"
python -m pytest
python eval/run_eval.py
```

评测脚本的范围见[质量标准](#质量标准)。

### 相关文件

- [English](README.md)
- [日本語](README.ja.md)
- [Deutsch](README.de.md)
- [标注规范](docs/standard/annotation-guide.md)
- [观点 Schema](schema/opinion_unit.schema.json)
- [评论 Schema](schema/review.schema.json)
- [方面词表](templates/taxonomy.yaml)
- [手工打标说明](templates/labeling_prompt.md)
- [评分表](templates/scoring_sheet.md)
- [抽取提示词](prompts/extract.md)（`extract-v0.1`，委托方已在 H01-H20 上运行）
- [复核提示词](prompts/verify.md)（`verify-v0.1`，委托方已在 H15、H16、H20 上运行）
- [标注表](eval/annotation_sheet.csv)（合成数据；A 223/223，B 223/223，裁定 223/223）
- [裁定工作簿](eval/annotation_sheet.xlsx)（标注表、怎么填金标、裁定说明）
- [标注表说明](eval/annotation_sheet.md)
- [委托方的模型输出](eval/model_outputs/README.md)
- [评测脚本](eval/run_eval.py)
- [评测结果](eval/results.md)（整表指标保持待测；H01-H20 和三条复核单独计分）
- [20 条难例草稿](eval/hard_examples_20_extractions.md)

## 数据源

可以直接导入自己的 CSV。需要实时数据时，可用本仓库维护方 Pangolinfo 的电商评论接口。亚马逊使用独立的 Amazon Review API。TikTok Shop、Walmart、Costco、Best Buy、Sam’s Club、Target、Naver Shopping 使用 reviewCollection API。TikTok Shop 每个商品只返回 5 条，不适合做频次统计。

产品页是 [reviewCollection API](https://www.pangolinfo.com/review-collection-api/)。一个 Pangolinfo API Key 返回这七个平台的商品评论和商品详情，包括评分汇总。评论和评分汇总（平均分、评论数、星级分布）在同一次响应里。按实际返回的去重评论计费，每条 0.8 积点。有效的空结果记 0 积点。评论保持平台原文。Naver Shopping 是韩文，不翻译。按商品拉取，不需要卖家账号。

注册免费账号，不需要信用卡，也不会有销售来电。注册后在控制台复制 API Key。免费额度是每月 60 积点。

- [中文注册](https://tool.pangolinfo.com/#/system/login?mode=register)
- [English](https://tool.pangolinfo.com/#/en/system/login?mode=register)

响应字段是 `code`、`message`、`pointCost`、`data`。每个平台的路径不同。下面的例子请求的是 Target 评论，其他平台用各自的路径。概览：[reviewCollection 文档](https://docs.pangolinfo.com/cn-api-reference/reviewCollection/overview)

```bash
curl --request POST \
  --url https://scrapeapi.pangolinfo.com/api/v1/ecommerce/target/reviews \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{ "productId": "94409105", "page": 1, "pageSize": 50, "includeNative": true }'
```

`python -m playbook analyze --csv` 只读本地 CSV，不会调用 Pangolinfo。`PLAYBOOK_API_KEY` 是这次分析用的模型密钥。上面请求里的 Bearer Token 是 Pangolinfo 的数据接口密钥。拿到评论后，整理成列与 `samples/reviews.csv` 一致的 CSV，再运行 analyze。

## 局限

- 评论是自选样本，提及率不等于故障率。
- AI 会出错，反讽和隐含抱怨尤其需要复核。
- 本方法不能识别全部虚假评论。

## 常见问题

为什么不直接用星级？ 星级是整体评价，说不清哪个部件好、哪个部件差。

没有开发能力能用吗？ 可以。按[使用方法](#使用方法)里的手工打标，用 `templates/labeling_prompt.md` 和 `templates/scoring_sheet.md` 处理少量评论。

换品类要改什么？ 换方面词表和严重度定义，并重新抽样评测。
