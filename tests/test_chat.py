import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.chat import chat_service
from app.modules.guides import guides_service
from app.modules.guides.guides_store import FileGuideStore


class FakeChatProvider:
    name = "fake"
    model = "fake-model"

    def __init__(self):
        self.calls = []

    async def chat_stream(self, *, system, messages):
        self.calls.append({"system": system, "messages": messages})
        for word in ["Start ", "with ", "Step 1."]:
            yield word


@pytest.fixture
def chat_client(tmp_path, guide_factory, monkeypatch):
    provider = FakeChatProvider()
    with TestClient(app) as test_client:
        guides_service.init_guides(FileGuideStore(tmp_path))
        guides_service.state.library = {"acme": guide_factory("acme", "Acme")}
        monkeypatch.setattr(chat_service, "get_provider", lambda name=None: provider)
        chat_service.state.limiter = None
        yield test_client, provider


def read_events(response) -> list[dict]:
    return [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]


def test_chat_streams_an_answer_grounded_in_the_guide(chat_client):
    client, provider = chat_client
    with client.stream("POST", "/chat/api_ask", json={"slug": "acme", "messages": [{"role": "user", "content": "Where do I start?"}]}) as response:
        assert response.status_code == 200
        events = read_events(response)

    text = "".join(event["text"] for event in events if event["type"] == "delta")
    assert text == "Start with Step 1."
    assert events[-1]["type"] == "done"

    system = provider.calls[0]["system"]
    assert "Acme" in system
    assert "Register the app" in system
    assert "research_log" not in system


def test_chat_rejects_unknown_guide_and_bad_history(chat_client):
    client, _ = chat_client
    missing = client.post("/chat/api_ask", json={"slug": "nope", "messages": [{"role": "user", "content": "hi"}]})
    assert missing.status_code == 404

    ends_with_assistant = client.post("/chat/api_ask", json={"slug": "acme", "messages": [{"role": "assistant", "content": "hi"}]})
    assert ends_with_assistant.status_code == 422


def test_chat_is_rate_limited(chat_client, monkeypatch):
    client, _ = chat_client
    monkeypatch.setattr(chat_service.state, "limiter", chat_service.RateLimiter(1, 100, 100))
    body = {"slug": "acme", "messages": [{"role": "user", "content": "first"}]}
    with client.stream("POST", "/chat/api_ask", json=body) as response:
        assert response.status_code == 200
        read_events(response)

    second = client.post("/chat/api_ask", json=body)
    assert second.status_code == 429
