from fastapi.testclient import TestClient
from hello_llm_service.llm import (
    ModelOutputError,
    UpstreamUnavailableError,
    get_llm_client,
)
from hello_llm_service.main import app
from hello_llm_service.models import LineItem, PurchaseRequest

client = TestClient(app)


class OverloadedLLM:
    def extract(self, email_text):
        raise UpstreamUnavailableError("down")


class BadOutputLLM:
    def extract(self, email_text):
        raise ModelOutputError("bad output")


class FakeLLM:
    def extract(self, email_text: str) -> PurchaseRequest:
        return PurchaseRequest(
            vendor="Hudson Valley Fasteners",
            items=[LineItem(description="1/2 in hex bolts", quantity=2)],
            needed_by=None,
            confidence=0.9,
        )


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_usage_returns_fields():
    response = client.get("/usage")
    assert response.status_code == 200
    assert response.json()["calls"] == 0


def test_upstream_outage_returns_503():
    app.dependency_overrides[get_llm_client] = lambda: OverloadedLLM()
    try:
        assert client.post("/extract", json={"email_text": "x"}).status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_model_output_returns_502():
    app.dependency_overrides[get_llm_client] = lambda: BadOutputLLM()
    try:
        assert client.post("/extract", json={"email_text": "x"}).status_code == 502
    finally:
        app.dependency_overrides.clear()


def test_extract_returns_purchase_request():
    app.dependency_overrides[get_llm_client] = lambda: FakeLLM()
    try:
        response = client.post("/extract", json={"email_text": "Need 2 boxes of bolts"})
        assert response.status_code == 200
        assert response.json()["vendor"] == "Hudson Valley Fasteners"
    finally:
        app.dependency_overrides.clear()


def test_empty_email_returns_422():
    response = client.post("/extract", json={"email_text": ""})
    assert response.status_code == 422
