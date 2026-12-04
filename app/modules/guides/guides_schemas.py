from typing import Literal

from pydantic import BaseModel, Field

Evidence = Literal["tested", "sourced", "uncertain"]
Actor = Literal["agent", "you", "agent_assists"]
Difficulty = Literal["easy", "medium", "hard"]
ApprovalRequired = Literal["no", "only_for_some_uses", "yes", "unknown"]
ManagedStatus = Literal["yes", "no", "not_oauth", "unknown"]


class Backed(BaseModel):
    evidence: Evidence = Field(
        description=(
            "tested: one of your probe tools ran and its result supports this (cite check_ids). "
            "sourced: a page you fetched or a search result supports this (cite source_urls exactly as seen). "
            "uncertain: inferred, outdated, or not confirmed."
        )
    )
    source_urls: list[str] = Field(description="URLs that support this claim. Only URLs you actually fetched or saw in search results.")
    check_ids: list[str] = Field(description="IDs like chk_3 from probe tool results that support this claim. Empty if none.")


class Fact(Backed):
    text: str = Field(description="One specific, checkable statement a developer can act on.")


class StepAction(BaseModel):
    text: str = Field(description="One action in a short imperative sentence, e.g. 'Click New OAuth App' or 'Paste the Redirect URI from Composio into Authorization callback URL'.")
    url: str = Field(
        description=(
            "Deep link to the exact page where this action happens (the specific settings page or form, "
            "e.g. https://github.com/settings/applications/new), or an empty string if the action has no page."
        )
    )


class Step(Backed):
    title: str = Field(description="Short imperative title, e.g. 'Register the OAuth app'.")
    actions: list[StepAction] = Field(description="2-6 bullets in order, one action each.")
    note: str = Field(description="One-sentence caution or tip for this step, or an empty string.")
    actor: Actor = Field(description="agent: an agent can do it unaided. you: needs the developer (login, legal, payment, judgment). agent_assists: agent prepares, developer finishes.")
    agent_help: str = Field(description="What an agent can do for this step, or empty string if nothing.")
    time_estimate: str = Field(description="Hands-on time for this step, e.g. '5 min'.")


class Blocker(Backed):
    title: str
    detail: str = Field(description="What blocks or delays developers and when it happens.")
    how_to_unblock: str = Field(description="Concrete way forward, including who to contact or what to prepare.")


class TechnicalDetail(Backed):
    label: str = Field(description="e.g. 'Authorization URL', 'Token URL', 'PKCE', 'Refresh tokens', 'Redirect URI rules', 'Scope docs'.")
    value: str


class Verdict(BaseModel):
    difficulty: Difficulty
    difficulty_reason: str = Field(description="One sentence on what makes it easy or hard.")
    hands_on_time: str = Field(description="Total active work for the developer, e.g. '20-40 min'.")
    approval_required: ApprovalRequired
    approval_wait: str = Field(description="Calendar time waiting on the provider, e.g. 'None', '1-3 business days', '2-6 weeks'.")
    time_to_first_test: str = Field(description="How soon the developer can connect a test account, e.g. '15 min (unverified/dev mode, own account only)'.")
    one_line: str = Field(description="One-line verdict for a list view, e.g. 'Self-serve in minutes; no review.'")


class Approval(Backed):
    summary: str = Field(description="What review or verification exists and what triggers it.")
    when_needed: str = Field(description="Which uses need it (e.g. public distribution, sensitive scopes, more than 100 users).")
    typical_wait: str
    reviewers_check: list[str] = Field(description="What reviewers look at or ask for.")


class AgentSplit(BaseModel):
    agent_can: list[str] = Field(description="Things an AI agent can do for the developer in this setup.")
    you_must: list[str] = Field(description="Things only the developer can do (accounts, legal acceptance, payment, videos, domain proof).")


class GuideDraft(BaseModel):
    """The guide as the research agent writes it."""

    app_name: str
    website: str
    developer_portal_url: str
    category: str = Field(description="e.g. 'Email', 'CRM', 'Commerce', 'Dev tools'.")
    summary: str = Field(description="2-3 sentences: what setting up this provider's OAuth app involves and the single biggest thing to plan for.")
    verdict: Verdict
    prerequisites: list[Fact] = Field(description="What the developer needs before starting (accounts, domain, privacy policy, plan tier).")
    steps: list[Step] = Field(description="Ordered steps from zero to a working OAuth app connected to Composio, then to production approval.")
    approval: Approval
    nuances: list[Fact] = Field(description="Gotchas that change the setup: user caps, scope tiers, token lifetimes, rate limits, regional or plan restrictions.")
    blockers: list[Blocker]
    technical: list[TechnicalDetail]
    agent_split: AgentSplit
    open_questions: list[str] = Field(description="What you could not verify and the developer should confirm.")


class Source(BaseModel):
    url: str
    title: str = ""
    kind: Literal["fetched", "search_result"]
    status_code: int | None = None


class Check(BaseModel):
    check_id: str
    name: str
    target: str
    passed: bool
    summary: str


class ComposioAuthScheme(BaseModel):
    """One way Composio can authenticate this toolkit, as Composio's toolkit API describes it."""

    mode: str
    managed: bool
    config_fields: list[str] = []
    optional_fields: list[str] = []
    redirect_uri: str = ""
    default_scopes: str = ""
    connect_fields: list[str] = []
    authorization_url: str = ""
    token_url: str = ""


class ComposioStatus(BaseModel):
    managed_oauth: ManagedStatus
    detail: str
    source_url: str
    toolkit_slug: str = ""
    auth_schemes: list[ComposioAuthScheme] = []
    auth_guide_url: str = ""
    checked_via: str = "directory"


class Review(BaseModel):
    reviewed: bool
    reviewed_on: str
    notes: list[str]


class GuideMeta(BaseModel):
    origin: Literal["library", "generated"]
    query: str
    provider: str
    model: str
    generated_at: str
    duration_seconds: float
    evidence_adjustments: int = 0


class Guide(GuideDraft):
    slug: str
    composio: ComposioStatus
    sources: list[Source]
    checks: list[Check]
    research_log: list[dict]
    review: Review | None = None
    meta: GuideMeta


class GuideSummary(BaseModel):
    slug: str
    app_name: str
    category: str
    difficulty: Difficulty
    one_line: str
    hands_on_time: str
    approval_wait: str
    origin: str
    reviewed: bool

    @classmethod
    def from_guide(cls, guide: Guide) -> "GuideSummary":
        return cls(
            slug=guide.slug,
            app_name=guide.app_name,
            category=guide.category,
            difficulty=guide.verdict.difficulty,
            one_line=guide.verdict.one_line,
            hands_on_time=guide.verdict.hands_on_time,
            approval_wait=guide.verdict.approval_wait,
            origin=guide.meta.origin,
            reviewed=bool(guide.review and guide.review.reviewed),
        )


class GuideSelectRequest(BaseModel):
    slug: str = Field(min_length=1, max_length=80)
