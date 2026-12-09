"""Extract opinions, check evidence, recheck the risky ones, then score.

Live mode calls a model. Replay mode reads a cache and does not call a model.
If an evidence or schema check fails, the live path retries that call once
and then puts the failing item on the review queue. Those items are not
aggregated. Out-of-vocabulary aspects are returned on a pending list. The
taxonomy file is not modified.
"""

from __future__ import annotations

import copy

from playbook.analysis_text import build_analysis_text
from playbook.cache import cache_key
from playbook.cost import CostGuard
from playbook.llm import build_messages, parse_opinions_payload, system_text
from playbook.scoring import aggregate_opinions
from playbook.taxonomy import Taxonomy
from playbook.validate import validate_opinion, validate_review


def dedupe_reviews(reviews: list[dict]) -> list[dict]:
    """Drop a repeated reviewId. Different ids are different reviews.

    Two buyers can use the same words. Collapsing them would undercount
    mention rates, including when the only difference is variant metadata.
    """

    seen_ids = set()
    output = []
    for review in reviews:
        review_id = review.get("reviewId")
        if review_id in seen_ids:
            continue
        seen_ids.add(review_id)
        output.append(review)
    return output


def conflicting_opinions(review: dict, opinions: list[dict]) -> list[dict]:
    """Product opinions whose polarity disagrees with the star.

    Logistics stays out of this check: a one-star review can praise the product
    and criticize shipping at the same time. Stars 1–2 conflict with a positive
    product opinion. Stars 4–5 conflict with a negative product opinion.
    """

    star = review.get("star")
    if not isinstance(star, (int, float)):
        return []
    selected = []
    for opinion in opinions:
        if opinion.get("type") == "logistics_service":
            continue
        polarity = opinion.get("polarity")
        if star <= 2 and polarity == "positive":
            selected.append(opinion)
        elif star >= 4 and polarity == "negative":
            selected.append(opinion)
    return selected


def recheck_reasons(review: dict, opinion: dict, opinions: list[dict]) -> list[str]:
    reasons = []
    if opinion.get("confidence") == "low":
        reasons.append("low_confidence")
    if "safety" in opinion.get("consequences", []):
        reasons.append("safety")
    if any(item is opinion for item in conflicting_opinions(review, opinions)):
        reasons.append("star_text_mismatch")
    return reasons


def apply_variant_metadata(opinion: dict, review: dict) -> dict:
    """Copy a metadata variant only when the opinion left the field null.

    A variant already taken from the text is kept. When both are empty, the
    field stays null. Nothing is inferred.
    """

    context = opinion.get("context")
    if not isinstance(context, dict):
        return opinion
    metadata = review.get("variant")
    if context.get("variant") is None and isinstance(metadata, str) and metadata != "":
        context["variant"] = metadata
    return opinion


def run_pipeline(
    reviews: list[dict],
    *,
    mode: str,
    taxonomy: Taxonomy,
    category: str,
    prompts: dict,
    client=None,
    model_extract: str | None = None,
    model_verify: str | None = None,
    cache=None,
    cost: CostGuard | None = None,
    replay_cache: dict | None = None,
    competitor_share: dict | None = None,
    ease: dict | None = None,
    population_star_distribution: dict | None = None,
) -> dict:
    if mode not in {"live", "replay"}:
        raise ValueError("mode must be live or replay")
    if mode == "live" and client is None:
        raise ValueError("live mode needs a configured model client")
    if mode == "replay" and replay_cache is None:
        raise ValueError("replay mode needs a replay cache")
    guard = cost or CostGuard()
    extract_prompt = prompts["extract"]
    verify_prompt = prompts["verify"]
    aspect_lines = taxonomy.prompt_lines(category)
    extract_system = system_text(extract_prompt, aspect_lines)
    verify_system = system_text(verify_prompt, aspect_lines)

    accepted: list[dict] = []
    queued: list[dict] = []
    pending: list[dict] = []
    recheck: list[dict] = []
    usage: list[dict] = []
    prepared = dedupe_reviews(reviews)

    for review in prepared:
        review_errors = validate_review(review)
        if review_errors:
            queued.append(_queue(review, "schema_invalid", detail=review_errors[0]))
            continue
        analysis = build_analysis_text(review.get("title"), review.get("content"))
        if mode == "replay":
            _consume_replay(
                review,
                analysis,
                replay_cache,
                taxonomy,
                category,
                accepted,
                queued,
                pending,
                recheck,
                usage,
            )
            continue
        _consume_live(
            review,
            analysis,
            client=client,
            model_extract=model_extract or "",
            model_verify=model_verify or model_extract or "",
            extract_prompt=extract_prompt,
            verify_prompt=verify_prompt,
            extract_system=extract_system,
            verify_system=verify_system,
            taxonomy=taxonomy,
            category=category,
            cache=cache,
            cost=guard,
            usage=usage,
            accepted=accepted,
            queued=queued,
            pending=pending,
            recheck=recheck,
        )

    model_calls = sum(
        1
        for item in usage
        if item.get("model") and not item.get("replay") and not item.get("cached")
    )
    safety = _safety_rows(accepted, queued)
    scores = aggregate_opinions(
        prepared,
        accepted,
        severity_table=taxonomy.severity_table(category),
        weights=taxonomy.priority_weights(category),
        competitor_share=competitor_share,
        ease=ease,
        population_star_distribution=population_star_distribution,
        min_reviews=taxonomy.min_reviews_for_conclusion(category),
    )
    return {
        "mode": mode,
        "replay": mode == "replay",
        "label": "REPLAY / 回放" if mode == "replay" else "LIVE",
        "models_tested_note": extract_prompt.get("models_tested_note") or "尚未测试 / not tested",
        "prompt_versions": {
            "extract": extract_prompt["version"],
            "verify": verify_prompt["version"],
        },
        "model_extract": model_extract,
        "model_verify": model_verify,
        "model_calls": model_calls,
        "opinions": accepted,
        "queued": queued,
        "pending_aspects": pending,
        "recheck_recommended": recheck,
        "safety_escalations": safety,
        "usage": usage,
        "cost": guard.snapshot(),
        "scores": scores,
        "taxonomy_path": str(taxonomy.source_path) if taxonomy.source_path else None,
    }


def _consume_live(
    review,
    analysis,
    *,
    client,
    model_extract,
    model_verify,
    extract_prompt,
    verify_prompt,
    extract_system,
    verify_system,
    taxonomy,
    category,
    cache,
    cost,
    usage,
    accepted,
    queued,
    pending,
    recheck,
):
    if cost.would_block():
        queued.append(_queue(review, "cost_cap", detail=cost.blocked_reason))
        return
    key = cache_key(model_extract, extract_prompt["version"], analysis) if cache is not None else None
    if cache is not None and key is not None:
        cached = cache.get(key)
        if cached is not None:
            usage.append(
                {
                    "model": cached.get("model") or model_extract,
                    "prompt_version": extract_prompt["version"],
                    "prompt_tokens": cached.get("prompt_tokens"),
                    "completion_tokens": cached.get("completion_tokens"),
                    "cached": True,
                    "replay": False,
                    "purpose": "extract",
                    "note": "cache hit",
                    "reviewId": review["reviewId"],
                }
            )
            good = copy.deepcopy(cached["opinions"])
            for opinion in good:
                opinion["reviewId"] = review["reviewId"]
            _route_good(
                review,
                analysis,
                good,
                taxonomy,
                category,
                client,
                model_verify,
                verify_prompt,
                verify_system,
                cost,
                usage,
                accepted,
                queued,
                pending,
                recheck,
                require_verify=True,
            )
            return

    kwargs = dict(
        review=review,
        analysis=analysis,
        client=client,
        model=model_extract,
        prompt=extract_prompt,
        system=extract_system,
        purpose="extract",
        task="Extract opinion units from the review data. Return JSON.",
        cost=cost,
        usage=usage,
    )
    first = _call_json(**kwargs, extra=None)
    if first["blocked"]:
        queued.append(_queue(review, "cost_cap", detail=cost.blocked_reason))
        return
    outcome = first
    if first["error"] or first["bad"]:
        second = _call_json(**kwargs, extra={"previous_error": first["error"] or _bad_detail(first["bad"])})
        if second["blocked"]:
            if first["error"]:
                queued.append(_queue(review, "cost_cap", detail=cost.blocked_reason or first["error"]))
                return
            outcome = first
        else:
            outcome = second
    if outcome["error"]:
        queued.append(_queue(review, "parse_error", detail=outcome["error"]))
        return
    for item in outcome["bad"]:
        queued.append(item)
    good = outcome["good"]
    if cache is not None and key is not None and not outcome["bad"] and not outcome["error"]:
        last = next(
            item
            for item in reversed(usage)
            if item.get("purpose") == "extract" and item.get("reviewId") == review["reviewId"]
        )
        cache.put(
            key,
            {
                "model": last.get("model"),
                "prompt_version": extract_prompt["version"],
                "prompt_tokens": last.get("prompt_tokens"),
                "completion_tokens": last.get("completion_tokens"),
                "opinions": copy.deepcopy(good),
            },
        )
    _route_good(
        review,
        analysis,
        good,
        taxonomy,
        category,
        client,
        model_verify,
        verify_prompt,
        verify_system,
        cost,
        usage,
        accepted,
        queued,
        pending,
        recheck,
        require_verify=True,
    )


def _call_json(
    review,
    analysis,
    *,
    client,
    model,
    prompt,
    system,
    purpose,
    task,
    extra,
    cost,
    usage,
) -> dict:
    if cost.would_block():
        return {"blocked": True, "error": cost.blocked_reason, "good": [], "bad": [], "opinions": []}
    messages = build_messages(
        system_text=system,
        task=task,
        review=review,
        analysis_text=analysis,
        extra=extra,
    )
    content, call_usage = client.complete(
        model=model,
        messages=messages,
        prompt_version=prompt["version"],
        purpose=purpose,
    )
    record = call_usage.as_dict()
    record["reviewId"] = review["reviewId"]
    usage.append(record)
    cost.record(call_usage.prompt_tokens, call_usage.completion_tokens)
    opinions, error = parse_opinions_payload(content)
    if error:
        return {"blocked": False, "error": error, "good": [], "bad": [], "opinions": []}
    good, bad = _split_valid(review, analysis, opinions)
    return {"blocked": False, "error": None, "good": good, "bad": bad, "opinions": opinions}


def _route_good(
    review,
    analysis,
    good,
    taxonomy,
    category,
    client,
    model,
    prompt,
    system,
    cost,
    usage,
    accepted,
    queued,
    pending,
    recheck,
    require_verify: bool,
):
    needs = []
    plain = []
    for opinion in good:
        reasons = recheck_reasons(review, opinion, good)
        if reasons:
            needs.append((opinion, reasons))
        else:
            plain.append(opinion)
    _accept_or_pending(review, plain, taxonomy, category, accepted, pending)
    if not needs:
        return
    if not require_verify:
        for opinion, reasons in needs:
            _accept_or_pending(review, [opinion], taxonomy, category, accepted, pending)
            recheck.append(
                {
                    "reviewId": review["reviewId"],
                    "reasons": reasons,
                    "second_pass": "not run",
                    "evidence": opinion.get("evidence"),
                    "replay": True,
                }
            )
        return
    if client is None or cost.would_block():
        reason = "cost_cap" if cost.would_block() else "verify_unavailable"
        for opinion, reasons in needs:
            queued.append(_queue(review, reason, opinion=opinion, detail=",".join(reasons)))
        return
    originals = [opinion for opinion, _reasons in needs]
    reason_map = {str(index): reasons for index, (_opinion, reasons) in enumerate(needs)}
    verified = _verify_with_retry(
        review,
        analysis,
        originals,
        reason_map,
        client,
        model,
        prompt,
        system,
        cost,
        usage,
    )
    if verified is None:
        for opinion, reasons in needs:
            queued.append(_queue(review, "verify_failed", opinion=opinion, detail=",".join(reasons)))
        return
    matched, unmatched = _match_subset(originals, verified, analysis, review)
    _accept_or_pending(review, matched, taxonomy, category, accepted, pending)
    for opinion in unmatched:
        reasons = recheck_reasons(review, opinion, originals)
        queued.append(_queue(review, "verify_failed", opinion=opinion, detail=",".join(reasons)))


def _verify_with_retry(review, analysis, originals, reason_map, client, model, prompt, system, cost, usage):
    def once(previous_error: str | None):
        extra = {
            "opinions_to_recheck": originals,
            "reasons": reason_map,
        }
        if previous_error:
            extra["previous_error"] = previous_error
        return _call_json(
            review,
            analysis,
            client=client,
            model=model,
            prompt=prompt,
            system=system,
            purpose="verify",
            task="Recheck only the listed opinions. Do not add opinions that were not listed.",
            extra=extra,
            cost=cost,
            usage=usage,
        )

    first = once(None)
    if first["blocked"]:
        return None
    problem = _subset_problem(originals, first)
    if problem is None and not first["error"]:
        return first["opinions"]
    second = once(first["error"] or problem)
    if second["blocked"] or second["error"]:
        return None
    if _subset_problem(originals, second):
        # Keep whatever valid subset matched; the caller queues the rest.
        return second["opinions"]
    return second["opinions"]


def _subset_problem(originals, outcome) -> str | None:
    if outcome["error"]:
        return outcome["error"]
    if outcome["bad"]:
        return _bad_detail(outcome["bad"])
    missing = []
    found = {(item.get("evidence"), item.get("start"), item.get("end")) for item in outcome["good"]}
    for opinion in originals:
        key = (opinion.get("evidence"), opinion.get("start"), opinion.get("end"))
        if key not in found:
            missing.append(opinion.get("evidence"))
    if missing:
        return "recheck did not return a valid opinion for: " + " | ".join(missing)
    return None


def _match_subset(originals, verified, analysis, review):
    buckets: dict[tuple, list] = {}
    for opinion in verified:
        if not isinstance(opinion, dict):
            continue
        opinion["reviewId"] = review["reviewId"]
        if validate_opinion(opinion, analysis):
            continue
        key = (opinion.get("evidence"), opinion.get("start"), opinion.get("end"))
        buckets.setdefault(key, []).append(opinion)
    matched = []
    unmatched = []
    for original in originals:
        key = (original.get("evidence"), original.get("start"), original.get("end"))
        found = buckets.get(key) or []
        if not found:
            unmatched.append(original)
            continue
        matched.append(found.pop(0))
    return matched, unmatched


def _consume_replay(review, analysis, replay_cache, taxonomy, category, accepted, queued, pending, recheck, usage):
    entry = (replay_cache.get("by_id") or {}).get(review["reviewId"])
    prompt_version = None if entry is None else entry.get("prompt_version") or replay_cache.get("prompt_version")
    usage.append(
        {
            "model": None,
            "prompt_version": prompt_version or replay_cache.get("prompt_version"),
            "prompt_tokens": None,
            "completion_tokens": None,
            "cached": True,
            "replay": True,
            "purpose": "replay",
            "note": "未记录 / not recorded",
            "reviewId": review["reviewId"],
        }
    )
    if entry is None or entry.get("analysis_text") != analysis:
        queued.append(_queue(review, "replay_cache_miss"))
        return
    opinions = copy.deepcopy(entry.get("opinions") or [])
    good, bad = _split_valid(review, analysis, opinions)
    for item in bad:
        queued.append(item)
    _route_good(
        review,
        analysis,
        good,
        taxonomy,
        category,
        client=None,
        model="",
        prompt={"version": prompt_version},
        system="",
        cost=CostGuard(),
        usage=usage,
        accepted=accepted,
        queued=queued,
        pending=pending,
        recheck=recheck,
        require_verify=False,
    )


def _accept_or_pending(review, opinions, taxonomy, category, accepted, pending):
    for opinion in opinions:
        apply_variant_metadata(opinion, review)
        proposed = opinion.get("aspect")
        canonical = taxonomy.canonical(proposed, category) if isinstance(proposed, str) else None
        if canonical is None:
            pending.append(
                {
                    "reviewId": review["reviewId"],
                    "aspect": proposed,
                    "evidence": opinion.get("evidence"),
                    "confirmed": False,
                }
            )
            continue
        stored = copy.deepcopy(opinion)
        stored["aspect"] = canonical
        accepted.append(stored)


def _split_valid(review, analysis, opinions):
    good = []
    bad = []
    for opinion in opinions:
        if isinstance(opinion, dict):
            opinion["reviewId"] = review["reviewId"]
        errors = validate_opinion(opinion, analysis)
        if errors:
            bad.append(
                _queue(
                    review,
                    "validation_failed",
                    opinion=opinion if isinstance(opinion, dict) else None,
                    detail="; ".join(errors),
                )
            )
        else:
            good.append(opinion)
    return good, bad


def _bad_detail(bad: list[dict]) -> str:
    parts = []
    for item in bad:
        evidence = ""
        opinion = item.get("opinion") or {}
        if isinstance(opinion, dict):
            evidence = str(opinion.get("evidence") or "")
        parts.append(f"{evidence}: {item.get('detail')}")
    return " | ".join(parts)


def _safety_rows(accepted: list[dict], queued: list[dict]) -> list[dict]:
    rows = []
    for opinion in accepted:
        if "safety" in opinion.get("consequences", []):
            rows.append(_safety_row(opinion, evidence_failed=False))
    for item in queued:
        opinion = item.get("opinion")
        if not isinstance(opinion, dict):
            continue
        if "safety" not in opinion.get("consequences", []):
            continue
        rows.append(_safety_row(opinion, evidence_failed=item.get("reason") == "validation_failed"))
    return rows


def _safety_row(opinion: dict, evidence_failed: bool) -> dict:
    experienced = opinion.get("experienced")
    return {
        "reviewId": opinion.get("reviewId"),
        "evidence": opinion.get("evidence"),
        "aspect": opinion.get("aspect"),
        "experienced": experienced,
        "consequences": list(opinion.get("consequences") or []),
        "escalated": True,
        "human_review": experienced in {"hypothetical", "reported"}
        or opinion.get("confidence") == "low"
        or evidence_failed,
        "exclude_from_negative_rate": experienced != "experienced",
    }


def _queue(review: dict, reason: str, opinion: dict | None = None, detail: str = "") -> dict:
    return {
        "reviewId": review.get("reviewId"),
        "reason": reason,
        "detail": detail,
        "opinion": opinion,
    }
