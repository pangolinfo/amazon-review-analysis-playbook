"""Command line.

``demo`` replays the bundled cache and does not read API keys.
``analyze`` is the live path and refuses to start without a configured model.
"""

from __future__ import annotations

import argparse
import sys

from playbook.cache import FileCache, load_replay_cache
from playbook.cost import CostGuard
from playbook.csv_import import load_reviews_csv
from playbook.datasources import readme_section
from playbook.llm import OpenAICompatibleClient, env_settings, load_dotenv, load_prompts
from playbook.paths import repo_root
from playbook.pipeline import run_pipeline
from playbook.report import format_report
from playbook.taxonomy import load_taxonomy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="playbook")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Replay cached results for the bundled sample. No API key.")
    analyze = sub.add_parser("analyze", help="Analyze a local CSV with a configured model.")
    analyze.add_argument("--csv", required=True, help="Local CSV path. URLs are rejected.")
    analyze.add_argument("--category", default="drinkware_tumbler")
    args = parser.parse_args(argv)
    if args.command == "demo":
        return demo()
    return analyze_csv(args.csv, args.category)


def demo() -> int:
    root = repo_root()
    cache = load_replay_cache(root / "samples" / "replay_cache.json")
    reviews = load_reviews_csv(root / "samples" / "reviews.csv")
    result = run_pipeline(
        reviews,
        mode="replay",
        taxonomy=load_taxonomy(),
        category="drinkware_tumbler",
        prompts=load_prompts(),
        replay_cache=cache,
    )
    sys.stdout.write(format_report(result))
    failures = [item for item in result["queued"] if item["reason"] in {"validation_failed", "replay_cache_miss"}]
    return 1 if failures else 0


def analyze_csv(csv_path: str, category: str) -> int:
    root = repo_root()
    load_dotenv(root / ".env")
    settings = env_settings()
    if not settings["api_key"] or not settings["api_base"] or not settings["model_extract"]:
        sys.stderr.write(
            "Live analysis needs a configured cloud or local model.\n"
            "Set PLAYBOOK_API_KEY, PLAYBOOK_API_BASE, and PLAYBOOK_MODEL_EXTRACT.\n"
            "See .env.example. Keys stay in the environment.\n"
            "The no-key path is: python3 -m playbook demo\n"
            "Data sources:\n"
            + readme_section("en")
            + "\n"
        )
        return 2
    reviews = load_reviews_csv(csv_path)
    guard = CostGuard(
        cap_usd=settings["cost_cap_usd"],
        price_input_per_1m=settings["price_input_per_1m"],
        price_output_per_1m=settings["price_output_per_1m"],
        token_cap=settings["token_cap"],
    )
    if guard.would_block() and "guess" in guard.blocked_reason:
        sys.stderr.write(guard.blocked_reason + "\n")
        return 2
    client = OpenAICompatibleClient(
        api_key=settings["api_key"],
        api_base=settings["api_base"],
        json_mode=settings["json_mode"],
    )
    cache = FileCache(root / settings["cache_path"])
    result = run_pipeline(
        reviews,
        mode="live",
        taxonomy=load_taxonomy(),
        category=category,
        prompts=load_prompts(),
        client=client,
        model_extract=settings["model_extract"],
        model_verify=settings["model_verify"],
        cache=cache,
        cost=guard,
    )
    sys.stdout.write(format_report(result))
    if result["pending_aspects"]:
        sys.stdout.write(
            "\nPending aspects were not added to templates/taxonomy.yaml. "
            "A human confirms a label before editing that file.\n"
        )
    return 0
