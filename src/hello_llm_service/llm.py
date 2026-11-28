from google import genai
from google.genai import types
from pydantic import ValidationError

from hello_llm_service.models import PurchaseRequest
from hello_llm_service.settings import get_settings

SYSTEM_PROMPT = (
    "Extract the purchase details from this supplier or internal email. "
    "Use the email's Date header to resolve relative dates. "
    "Never invent a date; use null if none is stated."
)


class ModelOutputError(Exception):
    pass


class LLMClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_model

    def extract(self, email_text: str) -> PurchaseRequest:
        response = self._client.models.generate_content(
            model=self._model,
            contents=email_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=PurchaseRequest,
                temperature=0.0,
            ),
        )
        try:
            return PurchaseRequest.model_validate_json(response.text)
        except ValidationError as e:
            raise ModelOutputError(f"Model output failed validation: {e}") from e


def get_llm_client() -> LLMClient:
    return LLMClient()
