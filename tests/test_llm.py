import json
from types import SimpleNamespace

from google.genai import errors
from hello_llm_service import llm as llm_module
from hello_llm_service.llm import LLMClient, UpstreamUnavailableError


class AlwaysDownModels:
    def __init__(self):
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        raise errors.ServerError(503, {"error": {"message": "high demand"}}, None)


def fake_response(payload: dict):
    """Mimics a Gemini response: .text is a JSON string, .usage_metadata has token counts."""
    return SimpleNamespace(
        text=json.dumps(payload),
        usage_metadata=SimpleNamespace(
            prompt_token_count=50, candidates_token_count=30, thoughts_token_count=0
        ),
    )


class SometimesDownModels:
    def __init__(self):
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        if self.calls == 2:
            return fake_response(
                {
                    "vendor": "Hudson Valley Fasteners",
                    "items": [{"description": "boxes of bolts", "quantity": 2}],
                    "needed_by": None,
                    "confidence": 0.9,
                }
            )
        raise errors.ServerError(503, {"error": {"message": "high demand"}}, None)


class FakeGenai:
    def __init__(self, models):
        self.models = models


def test_gives_up_after_max_attempts(monkeypatch):
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)
    models = AlwaysDownModels()
    client = LLMClient(genai_client=FakeGenai(models), model="fake-model")
    try:
        client.extract("Need 2 boxes of bolts")
        assert False, "expected UpstreamUnavailableError"
    except UpstreamUnavailableError:
        pass
    assert models.calls == llm_module.MAX_ATTEMPTS


def test_succeeds_after_second_attmept(monkeypatch):
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)
    models = SometimesDownModels()
    client = LLMClient(genai_client=FakeGenai(models), model="fake-model")

    result = client.extract("Need 2 boxes of bolts")
    assert models.calls == 2
    assert result.vendor == "Hudson Valley Fasteners"
    assert result.items[0].quantity == 2
