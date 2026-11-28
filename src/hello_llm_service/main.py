from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import ValidationError

from hello_llm_service.llm import LLMClient, get_llm_client
from hello_llm_service.models import ExtractRequest, PurchaseRequest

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
    except ValidationError as e:
        raise HTTPException(
            status_code=422, detail=f"Model output failed validation: {e}"
        )
