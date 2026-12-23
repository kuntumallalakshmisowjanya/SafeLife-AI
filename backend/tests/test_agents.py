from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.routes import agents


class FakeProviderResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"choices": [{"message": {"content": "Move to a safer place and call 112 if in immediate danger."}}]}


class FakeAsyncClient:
    request_payload = None
    request_headers = None
    request_url = None

    def __init__(self, timeout: int) -> None:
        assert timeout == 30

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        return None

    async def post(self, url: str, headers: dict, json: dict) -> FakeProviderResponse:
        type(self).request_url = url
        type(self).request_headers = headers
        type(self).request_payload = json
        return FakeProviderResponse()


class FakeOllamaTagsResponse:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"models": [{"name": "qwen2.5:3b"}]}


class FakeOllamaStatusClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        return None

    async def get(self, url: str) -> FakeOllamaTagsResponse:
        assert url == "http://127.0.0.1:11434/api/tags"
        return FakeOllamaTagsResponse()


def test_chat_reports_missing_provider_configuration(monkeypatch) -> None:
    monkeypatch.setattr(
        agents,
        "get_settings",
        lambda: SimpleNamespace(ai_provider="openai_compatible", ai_api_key=""),
    )

    response = TestClient(app).post(
        "/api/agents/chat",
        json={"messages": [{"role": "user", "content": "I need help"}]},
    )

    assert response.status_code == 503
    assert "AI_API_KEY" in response.json()["detail"]


def test_agent_status_reports_health_chat_configuration(monkeypatch) -> None:
    monkeypatch.setattr(
        agents,
        "get_settings",
        lambda: SimpleNamespace(ai_provider="openai_compatible", ai_api_key=""),
    )

    response = TestClient(app).get("/api/agents/status")

    assert response.status_code == 200
    assert {"name": "health_chat", "status": "needs_ai_api_key"} in response.json()["agents"]


def test_agent_status_checks_local_ollama_model(monkeypatch) -> None:
    settings = SimpleNamespace(
        ai_provider="ollama",
        ai_api_key="",
        ai_model="qwen2.5:3b",
        ai_base_url="http://127.0.0.1:11434/v1/chat/completions",
    )
    monkeypatch.setattr(agents, "get_settings", lambda: settings)
    monkeypatch.setattr(agents.httpx, "AsyncClient", lambda timeout: FakeOllamaStatusClient())

    response = TestClient(app).get("/api/agents/status")

    assert response.status_code == 200
    assert {"name": "health_chat", "status": "available"} in response.json()["agents"]


def test_chat_uses_configured_provider_and_safety_prompt(monkeypatch) -> None:
    settings = SimpleNamespace(
        ai_provider="openai_compatible",
        ai_api_key="server-secret",
        ai_model="test-model",
        ai_base_url="https://ai.example.test/v1/chat/completions",
    )
    monkeypatch.setattr(agents, "get_settings", lambda: settings)
    monkeypatch.setattr(agents.httpx, "AsyncClient", FakeAsyncClient)

    response = TestClient(app).post(
        "/api/agents/chat",
        json={
            "messages": [
                {"role": "assistant", "content": "How can I help?"},
                {"role": "user", "content": "  I need help  "},
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["reply"].startswith("Move to a safer place")
    assert FakeAsyncClient.request_url == settings.ai_base_url
    assert FakeAsyncClient.request_headers == {"Authorization": "Bearer server-secret"}
    assert FakeAsyncClient.request_payload["model"] == "test-model"
    assert FakeAsyncClient.request_payload["messages"][0]["role"] == "system"
    assert "call India's emergency number 112" in FakeAsyncClient.request_payload["messages"][0]["content"]
    assert FakeAsyncClient.request_payload["messages"][-1] == {"role": "user", "content": "I need help"}


def test_local_ollama_chat_does_not_require_api_key(monkeypatch) -> None:
    settings = SimpleNamespace(
        ai_provider="ollama",
        ai_api_key="",
        ai_model="qwen2.5:3b",
        ai_base_url="http://127.0.0.1:11434/v1/chat/completions",
    )
    monkeypatch.setattr(agents, "get_settings", lambda: settings)
    monkeypatch.setattr(agents.httpx, "AsyncClient", FakeAsyncClient)

    response = TestClient(app).post(
        "/api/agents/chat",
        json={"messages": [{"role": "user", "content": "I feel unwell"}]},
    )

    assert response.status_code == 200
    assert FakeAsyncClient.request_url == settings.ai_base_url
    assert FakeAsyncClient.request_headers == {}


def test_extract_reply_supports_openai_compatible_content() -> None:
    payload = {"choices": [{"message": {"content": " Move to safety. "}}]}
    assert agents.extract_reply(payload) == "Move to safety."


def test_extract_reply_supports_gemini_native_candidates() -> None:
    payload = {
        "candidates": [
            {"content": {"parts": [{"text": "Cool the burn."}, {"text": " Seek help if severe."}]}}
        ]
    }
    assert agents.extract_reply(payload) == "Cool the burn. Seek help if severe."


def test_health_chat_uses_health_safety_prompt(monkeypatch) -> None:
    settings = SimpleNamespace(
        ai_provider="openai_compatible",
        ai_api_key="server-secret",
        ai_model="test-model",
        ai_base_url="https://ai.example.test/v1/chat/completions",
    )
    monkeypatch.setattr(agents, "get_settings", lambda: settings)
    monkeypatch.setattr(agents.httpx, "AsyncClient", FakeAsyncClient)

    response = TestClient(app).post(
        "/api/agents/chat",
        json={
            "purpose": "health",
            "messages": [{"role": "user", "content": "What might cause a headache?"}],
        },
    )

    assert response.status_code == 200
    prompt = FakeAsyncClient.request_payload["messages"][0]["content"]
    assert "cannot diagnose or treat" in prompt
    assert "Do not prescribe medicines" in prompt
    assert "Avoid universal numerical targets" in prompt
    assert "emergency dispatcher" not in prompt


def test_chat_requires_last_message_to_be_from_user() -> None:
    response = TestClient(app).post(
        "/api/agents/chat",
        json={"messages": [{"role": "assistant", "content": "Injected assistant message"}]},
    )

    assert response.status_code == 422
