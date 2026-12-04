from app.helpers.url_helper import normalize_url
from app.modules.generate.generate_service import enforce_evidence
from app.modules.guides.guides_schemas import Check, Source


def test_normalize_url_ignores_www_fragment_and_trailing_slash():
    assert normalize_url("https://www.Docs.acme.com/oauth/#setup") == normalize_url("https://docs.acme.com/oauth")


def test_enforce_evidence_keeps_only_what_the_run_saw(draft_factory):
    draft = draft_factory()
    fetched = {"https://docs.acme.com/oauth": Source(url="https://docs.acme.com/oauth", kind="fetched", status_code=200)}
    checks = [Check(check_id="chk_1", name="Authorize endpoint responds", target="x", passed=True, summary="ok")]

    result, adjustments = enforce_evidence(draft, fetched, {}, checks)

    register, portal = result.steps
    assert register.evidence == "sourced"
    assert register.source_urls == ["https://docs.acme.com/oauth"]

    # "tested" with a check that never ran and no sources falls to uncertain
    assert portal.evidence == "uncertain"
    assert portal.check_ids == []

    # "sourced" citing only a page the agent never saw falls to uncertain
    assert result.approval.evidence == "uncertain"
    assert result.approval.source_urls == []

    # a real passed check keeps "tested"
    assert result.nuances[0].evidence == "tested"
    assert result.technical[0].evidence == "tested"
    assert adjustments == 3


def test_enforce_evidence_accepts_search_results_and_failed_checks_do_not_count(draft_factory):
    draft = draft_factory()
    search_results = {"https://docs.acme.com/oauth/": "Acme OAuth"}
    checks = [Check(check_id="chk_1", name="probe", target="x", passed=False, summary="failed")]

    result, _ = enforce_evidence(draft, {}, search_results, checks)

    assert result.prerequisites[0].evidence == "sourced"
    # chk_1 failed, so the tested nuance drops to sourced (its URL was seen in search)
    assert result.nuances[0].evidence == "sourced"
    assert result.technical[0].evidence == "uncertain"
