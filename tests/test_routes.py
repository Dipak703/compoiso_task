import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.generate import generate_service
from app.modules.generate.generate_tools import composio_directory
from app.modules.guides import guides_service
from app.modules.guides.guides_schemas import ComposioStatus
from app.modules.guides.guides_store import FileGuideStore
from app.utils.llm.llm_base import AgentRun


class FakeProvider:
    name = "fake"
    model = "fake-model"

    def __init__(self, draft):
        self.draft = draft

    async def run_agent(self, *, system, prompt, tools, execute_tool, output_model, on_event, max_turns):
        await on_event({"type": "search", "query": "acme oauth app"})

        return AgentRun(output=self.draft, search_results={"https://docs.acme.com/oauth": "Acme OAuth docs"}, turns=1)


@pytest.fixture
def client(tmp_path, guide_factory, draft_factory, monkeypatch):
    with TestClient(app) as test_client:
        guides_service.init_guides(FileGuideStore(tmp_path))
        guides_service.state.library = {"acme": guide_factory("acme", "Acme")}

        async def fake_lookup(slug, app_name):
            status = ComposioStatus(managed_oauth="no", detail="Bring your own app.", source_url="https://docs.composio.dev/toolkits/managed-auth")

            return status, True

        monkeypatch.setattr(composio_directory, "lookup", fake_lookup)
        monkeypatch.setattr(generate_service, "get_provider", lambda name=None: FakeProvider(draft_factory("Widgetly")))
        generate_service.state.limiter = None
        yield test_client


def test_pages_render(client):
    assert client.get("/").status_code == 200
    assert client.get("/method").status_code == 200

    start = client.get("/start")
    assert start.status_code == 200
    assert "10-minute tour" in start.text
    assert 'href="/guides/gmail"' in start.text

    page = client.get("/guides/acme")
    assert page.status_code == 200
    assert "Register the app" in page.text


def test_unknown_guide_is_a_404_page(client):
    response = client.get("/guides/does-not-exist")
    assert response.status_code == 404
    assert "No guide for" in response.text


def test_exports(client):
    markdown = client.get("/guides/acme.md")
    assert markdown.status_code == 200
    assert markdown.text.startswith("# Acme: OAuth app setup guide")

    data = client.get("/guides/acme.json").json()
    assert data["slug"] == "acme"


def test_api_select_all_and_select(client):
    body = client.post("/guides/api_selectall").json()
    assert body["success"] is True
    assert [item["slug"] for item in body["data"]] == ["acme"]

    one = client.post("/guides/api_select", json={"slug": "acme"}).json()
    assert one["data"]["app_name"] == "Acme"


def test_start_rejects_short_query(client):
    response = client.post("/generate/api_start", json={"query": "x"})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "query"


def test_existing_guide_short_circuits(client):
    response = client.post("/generate/api_start", json={"query": "acme"})
    assert response.status_code == 201
    assert response.json()["data"]["existing_slug"] == "acme"


def test_live_generation_end_to_end(client):
    started = client.post("/generate/api_start", json={"query": "widgetly.io"})
    assert started.status_code == 201
    run_url = started.json()["data"]["url"]
    run_id = run_url.rsplit("/", 1)[-1]

    assert client.get(run_url).status_code == 200

    events = []
    with client.stream("GET", f"/generate/{run_id}/events") as stream:
        for line in stream.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))

    kinds = [event["type"] for event in events]
    assert kinds[-1] == "done", events
    assert "search" in kinds
    assert "check" in kinds

    # A reconnecting browser sends the last event ID it saw and gets only what came after
    last_seen = len(events) - 2
    resumed = []
    with client.stream("GET", f"/generate/{run_id}/events", headers={"Last-Event-ID": str(last_seen)}) as stream:
        for line in stream.iter_lines():
            if line.startswith("data: "):
                resumed.append(json.loads(line[6:]))

    assert resumed == events[last_seen + 1:]

    guide = client.get("/guides/widgetly.json").json()
    assert guide["meta"]["origin"] == "generated"
    assert guide["composio"]["managed_oauth"] == "no"
    # the draft cites a page nobody saw and a check that never ran
    assert guide["meta"]["evidence_adjustments"] == 3
    assert guide["approval"]["evidence"] == "uncertain"
