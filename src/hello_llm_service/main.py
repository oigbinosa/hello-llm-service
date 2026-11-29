from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from hello_llm_service.llm import (
    LLMClient,
    ModelOutputError,
    UpstreamUnavailableError,
    get_llm_client,
)
from hello_llm_service.models import ExtractRequest, PurchaseRequest
from hello_llm_service.usage import UsageSummary, usage_tracker

app = FastAPI(title="hello-llm-service")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract")
def extract(
    body: ExtractRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> PurchaseRequest:
    try:
        return llm.extract(body.email_text)
    except ModelOutputError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    except UpstreamUnavailableError as e:
        raise HTTPException(
            status_code=503, detail="LLM provider unavailable; try again later"
        ) from e


@app.get("/usage")
def usage() -> UsageSummary:
    return usage_tracker.summary
