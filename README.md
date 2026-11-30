# hello-llm-service

A small FastAPI service that turns a free-text supplier email into a validated purchase request using Google Gemini's structured output, with retries, cost tracking, and tests that never call the real API.

## Example

**Request** `POST /extract`

```json
{
  "email_text": "From: Sarah Miller <s.miller@example.com>\nSubject: Quote #Q-2026-814\n\nHere is our quote: 25 units of 4-Inch Steel Ball Valves @ $1,420 each. All items will be delivered by December 11, 2026.\nBest,\nSarah Miller\nPipeline & Utility Supply Co."
}
```

**Response** `200 OK`

```json
{
  "vendor": "Pipeline & Utility Supply Co.",
  "items": [
    { "description": "4-Inch Steel Ball Valves", "quantity": 25 }
  ],
  "needed_by": "2026-12-11",
  "confidence": 0.95
}
```

## Quickstart

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone git@github.com:<your-username>/hello-llm-service.git
cd hello-llm-service
cp .env.example .env        # then fill in your values
uv sync
uv run fastapi dev src/hello_llm_service/main.py
```

Open http://localhost:8000/docs for the interactive API docs.

### Configuration (`.env`)

| Variable | Required | Description |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes | API key from Google AI Studio |
| `GEMINI_MODEL` | Yes | Gemini model name |
| `INPUT_PRICE_PER_M` | No | USD per 1M input tokens, for cost estimates (default 0) |
| `OUTPUT_PRICE_PER_M` | No | USD per 1M output tokens, for cost estimates (default 0) |

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Liveness check, returns `{"status": "ok"}` |
| `POST` | `/extract` | Extracts vendor, line items, deadline and a confidence score from an email |
| `GET` | `/usage` | Total calls, tokens and estimated cost since startup |

### Error responses

| Status | Meaning |
| --- | --- |
| `422` | The request body is invalid (for example, empty `email_text`) |
| `502` | The model returned output that failed validation, even after one corrective retry |
| `503` | Gemini was unavailable or rate-limiting after 3 attempts |
| `500` | An unexpected bug in the service |

## Design decisions

- **Structured output, validated twice.** The Pydantic model is sent to Gemini as the response schema, and the reply is re-validated with the same model, so custom rules (like `quantity >= 1`) always run on our side.
- **Retry only what is retryable.** 5xx and 429 responses are retried with exponential backoff (2s, 4s; 3 attempts). Other 4xx errors fail fast, because retrying a bad request can't succeed.
- **One corrective retry for bad output.** If the reply fails validation, the validation error is sent back to the model with a request to return corrected JSON. A second failure returns 502.
- **Invalid model output is a 502, not a 422.** The client's input was valid; the upstream model's response wasn't. 4xx codes are reserved for client mistakes.
- **Domain errors, translated at the edge.** `llm.py` raises `ModelOutputError` and `UpstreamUnavailableError` and knows nothing about HTTP; `main.py` maps them to status codes. Unknown errors are deliberately not caught, so they surface as 500s with a full traceback in the logs.
- **The LLM client is injected.** FastAPI's dependency injection lets tests swap in fakes, so the test suite is fast, free, and passes even when Gemini is down.
- **Every call is costed.** Token counts (including thinking tokens) and estimated cost are logged per call to `llm_usage.csv` and summarized at `/usage`. Failed-validation attempts are counted, because they are billed.
- **Never invent a date.** `needed_by` is optional, and the prompt instructs the model to return `null` when no date is stated, rather than guessing.

## Testing

```bash
uv run pytest -v
uv run ruff check .
```

Tests cover: health check, successful extraction, empty input, invalid model output, upstream outage, retry exhaustion, retry succeeding on the second attempt, and the usage endpoint. Gemini is replaced with fakes throughout; `time.sleep` is patched so retry tests run instantly.

## Project structure

```
src/hello_llm_service/
  main.py       # FastAPI app, endpoints, error-to-status mapping
  llm.py        # Gemini client: prompts, retries, validation
  models.py     # Pydantic models for requests and extractions
  usage.py      # Token and cost tracking, CSV log
  settings.py   # Typed configuration loaded from .env
tests/
  test_api.py   # Endpoint tests with a fake LLM client
  test_llm.py   # Retry logic tests with a fake Gemini client
```

## Known limitations

- Gemini's schema format doesn't support `exclusiveMinimum`, so quantity uses `ge=1` rather than `gt=0`.
- Usage totals are kept in memory and reset on restart (the CSV log persists).
- The confidence score is self-reported by the model and is not calibrated.
- Ambiguous dates (for example `05/12` from a UK supplier) depend on the model reading context; there is no explicit locale handling yet.

## Next steps

- Model fallback: switch to a backup model when the primary is overloaded.
- Route low-confidence extractions to a human review queue.
- Containerize and deploy to Cloud Run.