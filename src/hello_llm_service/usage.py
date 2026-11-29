import csv
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

from hello_llm_service.settings import get_settings

LOG_FILE = Path("llm_usage.csv")
FIELDS = [
    "timestamp",
    "model",
    "input_tokens",
    "output_tokens",
    "latency_s",
    "est_cost_usd",
]


class UsageSummary(BaseModel):
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    est_cost_usd: float = 0.0


class UsageTracker:
    def __init__(self) -> None:
        self.summary = UsageSummary()

    def record(self, model: str, usage) -> None:
        settings = get_settings()
        input_tokens = usage.prompt_token_count or 0
        output_tokens = (usage.candidates_token_count or 0) + (
            usage.thoughts_token_count or 0
        )
        cost = (
            input_tokens * settings.input_price_per_m
            + output_tokens * settings.output_price_per_m
        ) / 1_000_000

        self.summary.calls += 1
        self.summary.input_tokens += input_tokens
        self.summary.output_tokens += output_tokens
        self.summary.est_cost_usd += cost

    def _append_csv(self, model, input_tokens, output_tokens, cost) -> None:
        is_new = not LOG_FILE.exists()
        with LOG_FILE.open("a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerow(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "model": model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "est_cost_usd": round(cost, 6),
                }
            )


usage_tracker = UsageTracker()
