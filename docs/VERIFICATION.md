# Verification log

How guide content was checked against real sources, and what changed as a result. Each spot-checked guide also carries these notes on its page under "Spot check".

## How checks work

1. **Automatic, every guide.** After the agent writes a guide, code compares every cited URL and check ID with what the run actually observed: pages it fetched, search results the provider returned, and probes that passed. Unseen citations are removed, and the claim drops to `sourced` or `uncertain`. The count appears on the guide ("Code downgraded N claims").
2. **Probes, every guide.** The agent's "tested" evidence comes from requests it really made: portal URLs (status, redirects, login walls), OAuth discovery documents, and an authorize request with a fake client ID.
3. **Spot checks, a sample.** A separate verification pass re-reads the provider's official pages for a guide's highest-stakes claims (review requirements, timelines, user caps, scope classes) and records a verdict for each.

## Gmail (Google), spot-checked 2026-12-04

| Claim in the guide | Verdict | Official source |
|---|---|---|
| gmail.readonly, gmail.modify and `https://mail.google.com/` are restricted; gmail.send is sensitive | Confirmed | developers.google.com/workspace/gmail/api/auth/scopes |
| Server-side access to restricted data needs a third-party security assessment, repeated at least every 12 months | Confirmed | developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification |
| Unverified apps with sensitive/restricted scopes are capped at 100 new users over the project's lifetime | Confirmed (Google calls it a quota it may adjust) | support.google.com/cloud/answer/15549945, /7454865 |
| Testing-mode (External) refresh tokens expire after 7 days; up to 100 test users | Confirmed, **with an exception the guide missed** | developers.google.com/identity/protocols/oauth2; support.google.com/cloud/answer/15549945 |
| Internal (Workspace-only) apps don't need verification | Confirmed, **with a caveat the guide missed** | support.google.com/cloud/answer/13461325 |
| Timelines: brand 2-3 business days, sensitive 10 business days, restricted 6 weeks | **Disputed, then kept** (see below) | support.google.com/cloud/answer/13463817 |

**What we learned about evidence.** The verification pass first flagged the timelines as unsupported, because Google's developer pages say sensitive review "can take up to 10 days" and restricted review "can potentially take several weeks". But the page the guide cited, Google's verification FAQ (answer 13463817), lists 2-3 business days, 10 business days and 6 weeks as estimates that "are not guaranteed". The guide was right; the checker hadn't read the cited page. Google's own pages disagree with each other, so the guide now gives both wordings. This is why every claim carries its exact source: a reader, or a second pass, can settle a disagreement in one click.

**Corrections applied:**
- Added: the 7-day Testing expiry doesn't apply to apps requesting only basic profile scopes (openid, email, profile).
- Added: the Internal exemption doesn't cover domain-wide installs with sensitive or restricted scopes, and a Workspace admin may still need to allow restricted Gmail scopes.
- Reworded the review-wait text to show Google's FAQ estimates next to the developer-page wording.

**Could not verify:** none of the pages show a "last updated" date, so we can't confirm how current the figures are.

## Automatic checks in sample runs

| Guide | Searches | Pages read | Checks passed / run | Claims auto-adjusted |
|---|---|---|---|---|
| GitHub (OpenAI agent) | 5 | 5 | 4 / 6 | 0 |
| Gmail (OpenAI agent) | — | — | 9 / 10 | 3 |

Things these runs taught us, fixed in code:
- The first GitHub run's page fetches all failed (a double-decompression bug), so every claim was `sourced` from search results and none was `tested`. After the fix, the same run produced 4 passing probes.
- GitHub's authorize endpoint sends you to its login page before it validates the client ID, so a fake client ID can't prove the endpoint rejects unknown apps. The probe reports exactly what happened instead of claiming more.
- A login-wall detector that matched "auth" anywhere in a URL flagged Google's scopes documentation as a sign-in page. It now looks only for login and sign-in paths.
