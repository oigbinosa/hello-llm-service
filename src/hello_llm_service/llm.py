import time

from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from hello_llm_service.models import PurchaseRequest
from hello_llm_service.settings import get_settings
from hello_llm_service.usage import usage_tracker

SYSTEM_PROMPT = (
    "Extract the purchase details from this supplier or internal email. "
    "Use the email's Date header to resolve relative dates. "
    "Never invent a date; use null if none is stated."
)
MAX_ATTEMPTS = 3


class ModelOutputError(Exception):
    pass


class UpstreamUnavailableError(Exception):
    pass


class LLMClient:
    def __init__(self, genai_client=None, model: str | None = None) -> None:
        settings = get_settings() if genai_client is None or model is None else None
        self._client = genai_client or genai.Client(api_key=settings.gemini_api_key)
        self._model = model or settings.gemini_model
        self._config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=PurchaseRequest,
            temperature=0.0,
        )

    def extract(self, email_text: str) -> PurchaseRequest:
        response = self._call_model(email_text)
        try:
            return self._validate(response)
        except ValidationError as first_error:
            retry_prompt = (
                f"{email_text}\n\nYour previous answer failed validation:\n{first_error}\n"
                "Return corrected JSON only."
            )
            response = self._call_model(retry_prompt)
            try:
                return self._validate(response)
            except ValidationError as e:
                raise ModelOutputError(f"Model output failed validation: {e}") from e

    def _call_model(self, contents: str):
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                return self._client.models.generate_content(
                    model=self._model, contents=contents, config=self._config
                )
            except errors.ServerError as e:
                last_error = e
            except errors.ClientError as e:
                if e.code != 429:
                    raise
                last_error = e
            if attempt < MAX_ATTEMPTS:
                time.sleep(2**attempt)
        raise UpstreamUnavailableError(
            "Gemini unavailable after retries"
        ) from last_error

    def _validate(self, response) -> PurchaseRequest:
        usage_tracker.record(self._model, response.usage_metadata)
        return PurchaseRequest.model_validate_json(response.text)


def get_llm_client() -> LLMClient:
    return LLMClient()
