from fastapi.testclient import TestClient

from hello_llm_service.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


from hello_llm_service.llm import get_llm_client
from hello_llm_service.models import LineItem, PurchaseRequest


class FakeLLM:
    def extract(self, email_text: str) -> PurchaseRequest:
        return PurchaseRequest(
            vendor="Hudson Valley Fasteners",
            items=[LineItem(description="1/2 in hex bolts", quantity=2)],
            needed_by=None,
            confidence=0.9,
        )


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
