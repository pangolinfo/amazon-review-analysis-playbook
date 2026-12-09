"""Token accounting and an optional spend cap.

Prices are whatever the operator puts in the environment. This module does
not ship a price table. A USD cap without prices refuses the live run instead
of inventing a cost. Replay calls are not charged.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CostGuard:
    cap_usd: float | None = None
    price_input_per_1m: float | None = None
    price_output_per_1m: float | None = None
    token_cap: int | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    usd: float | None = None
    blocked: bool = False
    blocked_reason: str = ""
    events: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.cap_usd is not None and (
            self.price_input_per_1m is None or self.price_output_per_1m is None
        ):
            self.blocked = True
            self.blocked_reason = (
                "PLAYBOOK_COST_CAP_USD is set but token prices are not. "
                "Refusing to guess a price."
            )
        if self.cap_usd is not None and self.price_input_per_1m is not None:
            self.usd = 0.0

    def would_block(self) -> bool:
        if self.blocked:
            return True
        total_tokens = self.prompt_tokens + self.completion_tokens
        if self.token_cap is not None and total_tokens >= self.token_cap:
            self.blocked = True
            self.blocked_reason = self.blocked_reason or "token cap reached"
            return True
        if self.cap_usd is not None and self.usd is not None and self.usd >= self.cap_usd:
            self.blocked = True
            self.blocked_reason = self.blocked_reason or "USD cost cap reached"
            return True
        return False

    def record(self, prompt_tokens: int | None, completion_tokens: int | None, *, replay: bool = False) -> None:
        if replay:
            self.events.append(
                {
                    "replay": True,
                    "prompt_tokens": None,
                    "completion_tokens": None,
                    "note": "未记录 / not recorded",
                }
            )
            return
        if prompt_tokens is None or completion_tokens is None:
            self.blocked = True
            self.blocked_reason = (
                "The model response did not report token usage. "
                "Further calls are stopped so the cap is not bypassed with a guessed zero."
            )
            self.events.append({"usage_missing": True})
            return
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        if self.usd is not None and self.price_input_per_1m is not None and self.price_output_per_1m is not None:
            self.usd += (prompt_tokens / 1_000_000) * self.price_input_per_1m
            self.usd += (completion_tokens / 1_000_000) * self.price_output_per_1m
        total_tokens = self.prompt_tokens + self.completion_tokens
        if self.token_cap is not None and total_tokens >= self.token_cap:
            self.blocked = True
            self.blocked_reason = "token cap reached"
        if self.cap_usd is not None and self.usd is not None and self.usd >= self.cap_usd:
            self.blocked = True
            self.blocked_reason = "USD cost cap reached"

    def snapshot(self) -> dict:
        return {
            "cap_usd": self.cap_usd,
            "token_cap": self.token_cap,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "usd": self.usd,
            "blocked": self.blocked,
            "blocked_reason": self.blocked_reason,
            "prices_configured": self.price_input_per_1m is not None and self.price_output_per_1m is not None,
        }
