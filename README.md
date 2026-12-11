# Ecommerce review analysis: don't let the star rating speak for the customer

![A four-star review can contain both praise and a complaint, so the opinions need to be separated](assets/hero-v2-en.png)

Use AI to split each review into separate opinions, keep the original wording as evidence, and turn those opinions into decisions about sourcing, iteration, and product development.

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [Deutsch](README.de.md)

[How to use](#how-to-use) | [Method](#method) | [Quality bar](#quality-bar) | [Data sources](#data-sources)

## Does this sound familiar?

| Common approach | What goes wrong | What it costs you |
|---|---|---|
| Read only 1–2 star reviews | Complaints inside 4–5 star reviews get missed | Early defects stay hidden |
| Give the whole review one sentiment score | Praise and complaints cancel out into “neutral” | You lose both the selling point and the defect |
| Word clouds and keyword counts | “Doesn’t leak” and “leaks” both count as “leak” | The problem is overstated or misread |
| Mix shipping and support into product issues | The cause is wrong | You change the wrong thing |
| Ask a model to summarize | You can’t check it, and it may skip or invent details | You don’t trust the conclusion |
| Rank only by mention count | A rare safety issue lands near the bottom | The risk gets ignored |
| Analyze once and stop | You can’t tell whether the redesign worked | Iteration has no loop |

## One example

★★★★☆ “Keeps drinks hot all day. Love the color. But after a week the lid leaked and soaked my laptop bag.”

By stars, this is a positive review. By opinion:

| Evidence from the review | Aspect | Polarity | Type | Consequences | What to do |
|---|---|---|---|---|---|
| Keeps drinks hot all day | Insulation | Positive | Advantage | None | Keep it and use it as a selling point |
| Love the color | Appearance | Positive | Advantage | None | Keep it |
| But after a week the lid leaked and soaked my laptop bag. | Lid seal | Negative | Defect | Functional failure, property damage | Check the seal and run a durability test |

## How it works

```mermaid
flowchart LR
A[Reviews] --> B[Clean and dedupe] --> C[AI splits opinion units] --> D{Evidence check}
D -->|Pass| E[Map to the aspect list]
D -->|Fail or low confidence| H[Review queue]
H --> E
E --> F[Aggregate and score] --> G[Sourcing / iteration / PRD] --> I[Watch the redesign] --> A
```

## What is different

| | Star rating or whole-review sentiment | This repository |
|---|---|---|
| Unit of analysis | One review | One opinion |
| Mixed praise and complaint | Easy to cancel out | Recorded separately, never averaged |
| Can you check it? | Only a score | Every conclusion points back to the source text and reviewId |
| Quality | Rarely documented | Public annotation guide and evaluation script |
| Output | A sentiment report | Pain-point ranking, sourcing sheet, PRD |
| Data | Tied to one source | Your own CSV, or an API |

Plenty of commercial tools also do aspect-level analysis. This repository is about publishing the rules, making the result checkable, and letting you swap in your own category and model.

## Method

### 1. Opinion unit

Each opinion records:

| Field | Values |
|---|---|
| evidence | A contiguous span of the original review. Do not rewrite it |
| start / end | Position in the analysis text. 0-based, end-exclusive, counted in Unicode code points |
| aspect | Two levels, such as structure/seal |
| polarity | Positive, negative, neutral, uncertain |
| intensity | 1–3. This is how strongly the opinion is worded, not severity |
| type | Advantage, defect, unmet need, expectation mismatch, logistics or service, suggestion, other. Required. No blanks. A pure positive selling point is “advantage”. A neutral statement that fits nowhere else is “other”. A worry or hypothesis that cannot be placed in a more specific type is “other” |
| consequences | An array. Allowed values: none, inconvenience, functional failure, return, property damage, safety. “None” cannot sit beside another value |
| context | Fixed keys: scenario, usageDuration, variant, condition, comparisonTarget. If it isn’t mentioned, use null. Do not guess. variant may come from review metadata |
| experienced | Experienced firsthand, a worry or hypothesis, or reported by someone else |
| confidence | High, medium, low |

The unified review record has an optional `variant` field for variant metadata from the source.

### 2. Hard cases

| Case | Example | How to label it |
|---|---|---|
| Contrast | Looks good but it’s heavy | Split into two opinions. Sincere praise plus a complaint is also two opinions |
| Change over time | Great at first, broken after a month | Record the timing. Durability is its own opinion |
| Negation | Doesn’t leak at all | The seal is positive |
| Sarcasm | Great, it snapped in two days | One negative opinion. If you can’t tell whether it is sarcasm, mark confidence low and send it to the review queue |
| Condition | Fine with cold water, leaks with hot water | Record the trigger |
| Comparison | Lighter than the last brand | Record what it is compared with |
| Hypothesis | I’m worried the paint will chip later | Keep it, but leave it out of the negative mention rate and defect frequency. If it involves safety, send it to human review |
| Stars disagree with the text | 1 star: the cup is good, shipping was slow | Product positive, shipping negative |
| Other languages | Korean original | Keep the original evidence. Store a translation separately |

If the same sentence also describes something that already happened, that part is its own firsthand opinion.

### 3. Aggregation

- Report the positive mention rate and the negative mention rate for each aspect. Do not subtract one from the other.
- If one review says the same thing about the same aspect more than once, count it once.
- Include every star rating. If you sample by stars, weight the sample back to the real star distribution.
- Worries, hypotheses, and reported experiences stay in the data, but they do not count toward the negative mention rate or defect frequency.
- If the sample is too small, mark the conclusion “insufficient evidence”.

### 4. Pain-point priority

P = 100 × (0.4F + 0.3S/5 + 0.2G + 0.1E/5)

F is this pain point’s negative mention rate divided by the highest negative mention rate in the run. S is severity, 1–5. G is the share of competitors that have the same pain point. E is how easy it is to fix, 1–5. The weights can change. A safety issue is escalated on its own and is not pushed down by the ranking.

Default severity scores:

| Consequence | Score |
|---|---|
| None | 1 |
| Inconvenience | 2 |
| Functional failure | 3 |
| Return | 4 |
| Property damage | 4 |
| Safety | 5 |

An opinion’s S is the highest score among its consequences. A pain point’s S is the highest S among verified firsthand opinions for that pain point. Also report how many of those opinions there are. The score table can be configured per category.

### 5. From a finding to an action

| Situation | How to judge it |
|---|---|
| Sourcing | It is an opportunity only if several competitors have it, the consequence is serious, and the supply chain can fix it |
| Iteration | Prefer a problem that is unique to your product and rising recently |
| Product development | Each requirement states the evidence, the acceptance test, and the cost impact |
| Listing | If the problem is an expectation mismatch, fix the description first |

Reviews are not enough. Also check demand, margin, compliance, and patents.

## Quality bar

These are release targets for a full evaluation set. The measured column below is not yet measured. `eval/run_eval.py` does not turn the 223-row sheet into Cohen’s κ, aspect F1, mixed-review polarity accuracy, or safety recall, and there is no model prediction for every row.

| Metric | Target | Measured |
|---|---|---|
| Evidence can be found in the source text | 100% | not yet measured |
| Agreement between human annotators (Cohen’s κ) | ≥ 0.70 | not yet measured |
| Aspect F1 | ≥ 0.80 | not yet measured |
| Polarity accuracy on mixed reviews | ≥ 0.85 | not yet measured |
| Safety recall | ≥ 0.95 | not yet measured |

The annotation sheet has 223 synthetic reviews. Annotator A, annotator B, and the adjudicated gold are filled on all 223 rows. At least half the rows are hard cases. Cohen’s κ has not been calculated. The owner ran extract-v0.1 on H01-H20 with Gemini 4 Neon and Claude Sonnet 5.5, and ran verify-v0.1 on H15, H16, and H20 with Gemini Neon and the authoritative Claude verify (t58). Those two prompts were not run on the full 223-row sheet. A separate comparison in `eval/results.md` covers only that extraction and those three verify reviews.

## How to use

Pick the job you are doing: replay the sample, analyze your own CSV, or label by hand. Which hard examples have already been run, and why the full sheet is still not measured, sits in the [Quality bar](#quality-bar).

The command is still `python -m playbook`. `playbook` is the Python package name.

### Sample replay: no API key

Install from the repository root, then run the demo. It replays a cached result. It does not call a model, and it does not read a key.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m playbook demo
```

`python -m playbook demo` reads `samples/reviews.csv` and `samples/replay_cache.json`. The first line of the report is the replay banner. The report says this is a cached replay on the sample and that no model was called. Model calls are 0. Token usage for that run is not recorded. When competitor share G and fix-ease E are missing, pain-point priority P is not yet measured.

### Analyze your own review CSV

Keep the file on your machine. The columns match `samples/reviews.csv`:

`platform`, `productId`, `reviewId`, `star`, `date`, `title`, `content`, `purchased`, `variant`

The header has to include `platform`, `productId`, `reviewId`, and `content`. `platform`, `productId`, and `reviewId` cannot be empty. `star` is from 1 to 5, or leave it blank. `date`, `title`, `purchased`, and `variant` can be blank too. For `purchased`, `true`, `yes`, and `1` mean purchased; `false`, `no`, and `0` mean not purchased. Any other text is treated as “not provided”. Only a local path is accepted. This repository does not scrape Amazon HTML.

Copy `.env.example` to `.env` in the repository root and point it at a cloud or local OpenAI-compatible model:

- `PLAYBOOK_API_KEY`
- `PLAYBOOK_API_BASE`
- `PLAYBOOK_MODEL_EXTRACT`
- `PLAYBOOK_MODEL_VERIFY`

The run will not start without the first three. If `PLAYBOOK_MODEL_VERIFY` is empty, verification uses the extract model. The program reads `.env` from the repository root. If the same variable is already in the environment, that value wins. Keep keys in the environment. Do not put them in code, and do not commit `.env`.

The dollar cap and the token cap in `.env.example` can stay empty. That file does not set a token price. If `PLAYBOOK_COST_CAP_USD` is set and the prices are not, the run stops instead of guessing a price.

```bash
python -m playbook analyze --csv path/to/reviews.csv
```

You can leave `--category` off. The default is `drinkware_tumbler`, which is also the only category in `templates/taxonomy.yaml` today. The report starts with the live-analysis banner, meaning a configured model was called.

### No code

Split a small set of reviews with `templates/labeling_prompt.md`, and score priority with `templates/scoring_sheet.md`. Those two files are enough. You do not need the install or the commands above.

### Tests and the eval script

The three paths above do not need the tests. When you want to check the code locally, install the dev extra:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python eval/run_eval.py
```

What that eval script covers is in the [Quality bar](#quality-bar).

### Related files

- [简体中文](README.zh-CN.md)
- [日本語](README.ja.md)
- [Deutsch](README.de.md)
- [Annotation guide](docs/standard/annotation-guide.md)
- [Opinion schema](schema/opinion_unit.schema.json)
- [Review schema](schema/review.schema.json)
- [Taxonomy](templates/taxonomy.yaml)
- [Hand-labeling notes](templates/labeling_prompt.md)
- [Scoring sheet](templates/scoring_sheet.md)
- [Extract prompt](prompts/extract.md) (`extract-v0.1`, owner run on H01-H20)
- [Verify prompt](prompts/verify.md) (`verify-v0.1`, owner run on H15, H16, H20)
- [Annotation sheet](eval/annotation_sheet.csv) (synthetic; A 223/223, B 223/223, adjudicated 223/223)
- [Adjudicated workbook](eval/annotation_sheet.xlsx) (sheets, in order: the annotation table, how to fill the gold labels, and adjudication notes)
- [How to annotate](eval/annotation_sheet.md)
- [Owner model outputs](eval/model_outputs/README.md)
- [Evaluation script](eval/run_eval.py)
- [Results](eval/results.md) (full-sheet metrics stay not yet measured; H01-H20 and the three verify reviews are scored separately)
- [20 hard-example drafts](eval/hard_examples_20_extractions.md)

## Data sources

You can import your own CSV. For live data, the maintainer of this repository, Pangolinfo, provides ecommerce review APIs. Amazon reviews use the separate Amazon Review API. TikTok Shop, Walmart, Costco, Best Buy, Sam’s Club, Target, and Naver Shopping use the reviewCollection API. TikTok Shop returns only 5 reviews per product, so it is not suitable for frequency statistics.

The product page is the [reviewCollection API](https://www.pangolinfo.com/review-collection-api/). One Pangolinfo API key returns product reviews and product details for those seven platforms, including the rating summary. Reviews and the summary (average rating, review count, and star distribution) come back in the same response. Billing is per deduplicated review actually returned, 0.8 points each. A valid empty result is 0 points. Review text stays in the platform's original language. Naver Shopping is Korean and is left untranslated. You fetch by product, without a seller account.

Create a free account. No credit card, and no sales call. After registration, copy the API key from the console. The free tier is 60 credits per month.

- [English](https://tool.pangolinfo.com/#/en/system/login?mode=register)
- [Chinese](https://tool.pangolinfo.com/#/system/login?mode=register)

A response has the fields `code`, `message`, `pointCost`, and `data`. The path is different for each platform. The example below requests Target reviews. The other platforms have their own paths. Overview: [reviewCollection API docs](https://docs.pangolinfo.com/en-api-reference/reviewCollection/overview)

```bash
curl --request POST \
  --url https://scrapeapi.pangolinfo.com/api/v1/ecommerce/target/reviews \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{ "productId": "94409105", "page": 1, "pageSize": 50, "includeNative": true }'
```

`python -m playbook analyze --csv` reads a local CSV only. It does not call Pangolinfo. `PLAYBOOK_API_KEY` is the model key for that analysis. The bearer token in the request above is the Pangolinfo data API key. Once you have the reviews, put them in a CSV whose columns match `samples/reviews.csv`, then run analyze.

## Limitations

- Reviews are a self-selected sample. A mention rate is not a failure rate.
- AI makes mistakes. Sarcasm and implied complaints especially need a second look.
- This method does not catch every fake review.

## FAQ

Why not just use stars? A star rating is an overall verdict. It doesn’t say which part is good and which part is bad.

Can I use this without writing code? Yes. Follow the hand-labeling path in [How to use](#how-to-use): `templates/labeling_prompt.md` and `templates/scoring_sheet.md`.

What changes when I switch categories? Replace the aspect list and the severity definitions, then sample again and re-evaluate.
