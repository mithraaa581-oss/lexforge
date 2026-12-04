"""Phase 0 smoke tests (no Gemini call, so they run without an API key)."""
from fastapi.testclient import TestClient

from app.main import app
from app.models import DISCLAIMER

client = TestClient(app)


def test_hello():
    body = client.get("/api/hello").json()
    assert body["message"] == "Hello from LexForge"
    assert body["disclaimer"] == DISCLAIMER


def test_unknown_api_path_is_404():
    assert client.get("/api/does-not-exist").status_code == 404
