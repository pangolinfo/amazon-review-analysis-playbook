"""Text report for a pipeline run.

Replay runs are labeled as replays. Priority stays 待测 when G or E was not
supplied. Positive and negative mention rates are printed separately.
"""

from __future__ import annotations

from playbook.scoring import PENDING


def format_report(result: dict) -> str:
    lines = []
    if result.get("replay"):
        lines.append("REPLAY / 回放")
        lines.append("This is a replay of cached AI results on sample data. No model was called.")
        lines.append("这是样例数据上的缓存结果回放，没有调用模型。")
    else:
        lines.append("LIVE / 实时分析")
        lines.append("A configured model was called for this run.")
    lines.append(f"Models tested / 已测试模型: {result.get('models_tested_note')}")
    lines.append(
        "Prompt versions / 提示词版本: "
        f"extract {result['prompt_versions']['extract']}, verify {result['prompt_versions']['verify']}"
    )
    lines.append(f"Model calls / 模型调用次数: {result.get('model_calls')}")
    token_note = _token_line(result)
    lines.append(token_note)
    scores = result["scores"]
    if scores.get("insufficient_evidence"):
        lines.append(
            "Sample size / 样本量: "
            f"{scores['review_count']} < {scores['min_reviews_for_conclusion']}. "
            "结论标记为证据不足。Rates below are still the computed counts."
        )
    else:
        lines.append(f"Reviews / 评论数: {scores['review_count']}")
    lines.append("Star weighting / 星级加权: " + ("applied" if scores.get("star_weighting") == "population" else "not applied; every review weight is 1"))
    lines.append("Positive and negative mention rates are reported separately and are not subtracted.")
    lines.append("正面提及率与负面提及率分开列出，不相减。")
    lines.append("")
    lines.append("Aspect rates / 方面提及率")
    if not scores["pain_points"]:
        lines.append("(no accepted opinions)")
    for item in scores["pain_points"]:
        lines.append(
            " | ".join(
                [
                    item["aspect"],
                    f"positive {item['positive_review_count']}/{scores['review_count']} ({_num(item['positive_mention_rate'])})",
                    f"negative {item['negative_review_count']}/{scores['review_count']} ({_num(item['negative_mention_rate'])})",
                    f"defect reviews {item['defect_review_count']}",
                    f"S {item['severity_S'] if item['severity_S'] is not None else PENDING}",
                    f"occurrence {item['occurrence_count']}",
                    f"P {item['P_display']}",
                    "safety escalated" if item["safety_escalated"] else "safety no",
                    "证据不足" if item["insufficient_evidence"] else "样本量达到配置下限",
                ]
            )
        )
    lines.append("")
    lines.append("Safety escalations / 安全升级（不因提及少而从名单移除）")
    if not result["safety_escalations"]:
        lines.append("(none)")
    for row in result["safety_escalations"]:
        human = "human review" if row["human_review"] else "counted with escalation"
        lines.append(
            f"{row['reviewId']} | {row['aspect']} | {row['experienced']} | {human} | {row['evidence']}"
        )
    lines.append("")
    lines.append("Review queue / 复核队列")
    if not result["queued"]:
        lines.append("(empty)")
    for item in result["queued"]:
        lines.append(f"{item['reviewId']} | {item['reason']} | {item.get('detail') or ''}")
    lines.append("")
    lines.append("Second pass / 第二模型复核")
    if result.get("replay"):
        lines.append("not run (replay). Items below would be rechecked in a live run; cached opinions are still listed above.")
        lines.append("未执行（回放）。下面这些条目在实时运行中会交给第二模型，回放结果仍保留在上面的提及率里。")
    if not result["recheck_recommended"] and not result.get("replay"):
        lines.append("(no held-out recheck items)")
    for item in result["recheck_recommended"]:
        lines.append(f"{item['reviewId']} | {','.join(item['reasons'])} | {item.get('second_pass')} | {item.get('evidence')}")
    lines.append("")
    lines.append("Pending aspects / 待定方面（未写入词表）")
    if not result["pending_aspects"]:
        lines.append("(none)")
    for item in result["pending_aspects"]:
        lines.append(f"{item['reviewId']} | {item['aspect']} | confirmed={item['confirmed']}")
    lines.append("")
    lines.append("G and E were not inferred. Where either is missing, P is 待测.")
    return "\n".join(lines) + "\n"


def _token_line(result: dict) -> str:
    if result.get("replay"):
        return "Token usage / 令牌用量: 未记录 / not recorded (replay)"
    prompt = 0
    completion = 0
    missing = False
    for item in result.get("usage") or []:
        if item.get("replay") or item.get("cached"):
            continue
        if item.get("prompt_tokens") is None or item.get("completion_tokens") is None:
            missing = True
            continue
        prompt += item["prompt_tokens"]
        completion += item["completion_tokens"]
    if missing and prompt == 0 and completion == 0:
        return "Token usage / 令牌用量: 未记录 / not recorded"
    return f"Token usage / 令牌用量: prompt {prompt}, completion {completion}"


def _num(value: float) -> str:
    return f"{value:.4f}"
