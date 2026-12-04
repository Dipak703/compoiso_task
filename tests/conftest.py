import os

# Tests never touch the real database or paid model APIs
os.environ["DATABASE_URL"] = ""
os.environ["APP_ENV"] = "test"

import pytest  # noqa: E402

from app.config.settings import get_settings  # noqa: E402
from app.modules.guides.guides_schemas import (  # noqa: E402
    AgentSplit,
    Approval,
    ComposioStatus,
    Fact,
    Guide,
    GuideDraft,
    GuideMeta,
    Step,
    StepAction,
    TechnicalDetail,
    Verdict,
)

get_settings.cache_clear()


def make_draft(app_name: str = "Acme", seen_url: str = "https://docs.acme.com/oauth", unseen_url: str = "https://made-up.example/page") -> GuideDraft:
    return GuideDraft(
        app_name=app_name,
        website="https://acme.com",
        developer_portal_url="https://developer.acme.com",
        category="Testing",
        summary="Acme has a self-serve OAuth app flow.",
        verdict=Verdict(
            difficulty="easy",
            difficulty_reason="Self-serve, no review.",
            hands_on_time="10 min",
            approval_required="no",
            approval_wait="None",
            time_to_first_test="10 min",
            one_line="Self-serve in minutes.",
        ),
        prerequisites=[Fact(text="An Acme account.", evidence="sourced", source_urls=[seen_url], check_ids=[])],
        steps=[
            Step(
                title="Register the app",
                actions=[StepAction(text="Open the developer portal and create an app.", url=seen_url)],
                note="",
                actor="you",
                agent_help="",
                time_estimate="5 min",
                evidence="sourced",
                source_urls=[seen_url, unseen_url],
                check_ids=[],
            ),
            Step(
                title="Check the portal",
                actions=[StepAction(text="Confirm the portal loads.", url="")],
                note="Needs a login.",
                actor="agent",
                agent_help="Verifies the URL.",
                time_estimate="1 min",
                evidence="tested",
                source_urls=[],
                check_ids=["chk_99"],
            ),
        ],
        approval=Approval(summary="No review.", when_needed="Never", typical_wait="None", reviewers_check=[], evidence="sourced", source_urls=[unseen_url], check_ids=[]),
        nuances=[Fact(text="Tokens expire after an hour.", evidence="tested", source_urls=[seen_url], check_ids=["chk_1"])],
        blockers=[],
        technical=[TechnicalDetail(label="Authorization URL", value="https://acme.com/oauth/authorize", evidence="tested", source_urls=[], check_ids=["chk_1"])],
        agent_split=AgentSplit(agent_can=["Research"], you_must=["Sign in"]),
        open_questions=[],
    )


def make_guide(slug: str = "acme", app_name: str = "Acme") -> Guide:
    draft = make_draft(app_name)

    return Guide(
        **draft.model_dump(),
        slug=slug,
        composio=ComposioStatus(managed_oauth="unknown", detail="Not listed.", source_url="https://docs.composio.dev/toolkits/managed-auth"),
        sources=[],
        checks=[],
        research_log=[],
        meta=GuideMeta(origin="library", query=app_name, provider="test", model="test", generated_at="2026-12-04T00:00:00+00:00", duration_seconds=1.0),
    )


@pytest.fixture
def guide_factory():
    return make_guide


@pytest.fixture
def draft_factory():
    return make_draft
