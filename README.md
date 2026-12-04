# OAuth Pathfinder

**Look up an app and find out what it takes to get your own OAuth app working with that provider, and approved.**

Each guide answers the question a developer has before they start: *is this an hour of work or weeks of waiting?* It then gives the exact steps, says which ones an agent can do for you, lists what can get you blocked, and backs every claim with evidence. If the library doesn't have the app you typed, an agent researches it live and writes a new guide in 1–3 minutes.

Built as a take-home assessment for Composio (APM Integrations).

| | |
|---|---|
| **Live app** | **https://147-93-27-222.sslip.io** |
| **New here?** | [**Start here: a 10-minute tour**](docs/START_HERE.md) (also on the site at `/start`) |
| **Stack** | Python 3.13 · FastAPI · Jinja2 · Server-Sent Events · Pydantic · Postgres (optional) |
| **Models** | Anthropic (Claude Opus 5.5) and OpenAI, behind one provider interface |
| **Library** | 7 curated guides (GitHub, Gmail, Microsoft Outlook, Notion, Shopify, Slack, Zoom), plus Xero, generated live on the deployed site |
| **Quality** | 33 tests passing with a fake model provider (no paid calls), `ruff` clean |
| **How claims were checked** | The `/method` page on the site, and [docs/VERIFICATION.md](docs/VERIFICATION.md) |

---

## The problem

A developer's agent connects its users to apps through Composio. Composio runs managed OAuth apps for about 139 toolkits, but about 548 need the developer's own OAuth app. Many teams also move off the managed app for branding, scopes or rate limits.

Registering an OAuth app is usually quick. **Approval is where the time goes**: Google's sensitive- and restricted-scope verification, marketplace reviews, partner programs. Developers can't easily tell up front whether they face an hour of work or weeks of waiting, so every guide leads with that answer.

## What a guide gives you

- **A verdict first:** difficulty, hands-on time, **wait for review**, and time to a first test connection. Hands-on work and waiting are shown separately because they block a launch in different ways.
- **Composio status, from Composio's own API:** whether Composio already offers a managed app, which auth methods it supports, the exact fields its auth config form asks for, and the redirect URI to register with the provider (with a Copy button).
- **Steps as short bullets**, each with a deep link to the exact page, and each labeled **agent**, **you**, or **agent helps, you finish**.
- **Approval requirements, nuances and blockers:** scope classes, review requirements, user caps, domain checks, demo videos, security assessments.
- **Evidence on every claim:** **tested**, **sourced** or **uncertain** (see [How claims stay honest](#how-claims-stay-honest)).
- **Ask AI:** a chat that answers only from that guide, cites step numbers and sources, and says so when the guide doesn't cover something.
- **Three ways to share:** a permanent page, a Markdown export (for tickets, PRs and docs) and JSON (for agents that read the guide themselves).

## The library

The verdicts below come from the committed guides in [data/guides/](data/guides/).

| App | Difficulty | Hands-on time to first test | Wait for review | Composio-managed app? |
|---|---|---|---|---|
| GitHub | Easy | 15–30 min | None for ordinary OAuth use; no fixed timeline for a Marketplace listing | Yes |
| Notion | Easy | 20–40 min | None for OAuth use; 5–10 business days for Marketplace review | Yes |
| Microsoft Outlook (Graph) | Medium | 30–60 min | None for single-tenant use; about 3–5 business days for publisher verification when it's required | Yes |
| Shopify | Medium | 30–60 min | None for custom distribution; about 30 days for public review (community-reported, marked uncertain) | **No: bring your own** |
| Slack | Medium | 30–90 min | None for a private app; Slack publishes no fixed review time for its Marketplace | Yes |
| Zoom | Medium | 45–90 min | None for private apps; no fixed review time for the Marketplace | Yes |
| Gmail | Hard | 30–60 min | 2–3 business days for brand verification, about 10 business days for sensitive scopes, about 6 weeks for restricted scopes (security assessment not included) | Yes |
| Xero *(generated live)* | Medium | 30–60 min | None for private testing; no official certification SLA found | **No: bring your own** |

These apps were picked to cover the range: self-serve and instant (GitHub, Notion), tenant and consent complexity (Microsoft), marketplace review (Shopify, Slack, Zoom), and the hardest common case, Google restricted scopes (Gmail). Xero was typed into the deployed site and researched live in about two minutes; it is stored in the database, not in `data/guides/`.

## Key decisions

| Decision | Why |
|---|---|
| Lead every guide with a verdict | It's the first thing a developer needs to plan a launch. |
| Label every step **agent**, **you**, or **agent helps, you finish** | The brief asks where an agent helps and where the developer takes over. Creating accounts, accepting legal terms, payment, domain proof and demo videos stay with the developer. |
| **Code enforces evidence**, not the prompt | Models over-claim. After generation, code checks every cited URL and check ID against what the run actually observed. It drops citations to pages the agent never saw and downgrades the claim. Each guide shows how many claims were adjusted. |
| The agent **tries what is safe to try** | It checks that portal URLs are live and whether they need a login, reads OAuth discovery documents, and sends a harmless authorize request with a fake client ID. Those results are the "tested" evidence. It never signs up, signs in or submits an app. |
| Code asks **Composio's toolkit API** before the agent starts | "Can I start on Composio's managed app today?", which fields Composio's auth config needs, and which redirect URI to register are never model guesses. The agent receives them as a check and must use them verbatim, which makes the Composio steps "tested". Without a Composio key, the public managed-auth directory is the fallback. |
| Works with either model provider | One interface, with adapters for Anthropic and OpenAI on their official SDKs. Each uses its own built-in web search plus the shared probe tools. Config sets the default, and the home page lets you pick when both are configured. |
| Deep links are marked **checked** or **unverified** | Links the agent opened during research are "checked"; links it only suggested are "unverified". |
| A small, varied library plus live generation | Seven well-researched guides rather than 100 thin ones. [scripts/build_library.py](scripts/build_library.py) uses the same agent as the site, so growing to 100 is a batch run plus human review. |

## How it works

```
query ──► slug ──► in the library? ──yes──► open guide
                         │ no
                         ▼
   Composio directory check (code) ──► agent loop (Claude or OpenAI)
                                         • provider's built-in web search
                                         • fetch_page / check_url
                                         • probe_oauth_metadata / probe_authorize_endpoint
                                         ▼
                           structured guide (Pydantic schema)
                                         ▼
                 evidence enforcement (code) ──► save ──► live page via SSE
```

The agent's tools, in [app/modules/generate/generate_tools.py](app/modules/generate/generate_tools.py):

| Tool | What it does |
|---|---|
| `fetch_page` | Reads a public page and returns its text. The text is treated as data, never as instructions. |
| `check_url` | Records the status, redirects and whether a login wall appears. |
| `probe_oauth_metadata` | Reads the provider's OAuth / OpenID discovery document. |
| `probe_authorize_endpoint` | Sends an authorize request with a fake client ID to confirm the endpoint exists and how it responds. |

While a guide is being generated, the browser watches the run live over Server-Sent Events. When the run finishes, the guide is saved and gets its own permanent page.

## How claims stay honest

| Label | Meaning | Enforced by |
|---|---|---|
| **tested** | One of our own probes ran during this run and passed | The check ID must exist in the run's passed checks |
| **sourced** | A page the agent actually fetched, or a search result it actually got, supports the claim | Every cited URL must be in the run's fetched pages or search results |
| **uncertain** | Neither of the above, for example a community-reported review time | Anything that fails the two checks above is downgraded to this |

The logic is `enforce_evidence` in [app/modules/generate/generate_service.py](app/modules/generate/generate_service.py), and it is covered by [tests/test_evidence.py](tests/test_evidence.py).

The Gmail guide, the hardest case in the library, was also **spot-checked**: its highest-stakes claims (review requirements, timelines, user caps, scope classes) were re-read against Google's official pages in a separate pass, and the guide was corrected where it fell short. The verdicts, the fixes, and what the automatic checks found in sample runs are recorded in [docs/VERIFICATION.md](docs/VERIFICATION.md). The spot-check notes also appear on the guide's page.

## Run it locally

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env              # then add at least one model API key
uv run python -m scripts.dev      # http://127.0.0.1:8000
```

`scripts.dev` works on every OS. On Windows it switches to an event loop that psycopg's async driver supports. On macOS and Linux, `uv run uvicorn app.main:app --reload` also works.

You can browse the library without any API key. Live generation and Ask AI need at least one model key.

### Configuration

All settings are read in one place, [app/config/settings.py](app/config/settings.py). The template is [.env.example](.env.example).

| Variable | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | One model key is required | Enables Claude (default model `claude-opus-5-5`) |
| `OPENAI_API_KEY` + `OPENAI_MODEL` | One model key is required | Enables OpenAI |
| `LLM_PROVIDER` | No | Default provider: `anthropic` or `openai` |
| `DATABASE_URL` | No | Postgres (Supabase). Use the **Session pooler** string: the direct `db.<project>.supabase.co` host is IPv6-only. Without it, generated guides are saved to `data/generated/`. |
| `COMPOSIO_API_KEY` | No | Uses Composio's toolkit API for auth methods, auth config fields, redirect URI and managed status. Without it, only the public managed-auth directory is used. |
| `GENERATE_RATE_LIMIT_PER_HOUR` | No | Live runs cost money, so they are limited per IP (default 10/hour). Global hourly and daily caps also apply. |

## Tests and lint

```bash
uv run pytest          # 33 tests, using a fake model provider: no network, no paid calls
uv run ruff check .
```

| File | Covers |
|---|---|
| [tests/test_evidence.py](tests/test_evidence.py) | Evidence enforcement: claims are downgraded when citations or checks weren't observed |
| [tests/test_routes.py](tests/test_routes.py) | Pages, 404 page, exports, JSON API, input validation, and a full live-generation run with the fake provider |
| [tests/test_chat.py](tests/test_chat.py) | Ask AI answers grounded in the guide, input validation, rate limiting |
| [tests/test_composio.py](tests/test_composio.py) | Reading Composio toolkit data and managed-app status, and the brief handed to the agent |
| [tests/test_helpers.py](tests/test_helpers.py) | URL safety (private addresses blocked, public ones allowed) and slugs |

## Scripts

```bash
# Build or rebuild library guides with the same agent the site uses
uv run python -m scripts.build_library gmail slack "microsoft outlook" --provider anthropic

# Refresh only the Composio section of library guides (no model calls)
uv run python -m scripts.refresh_composio
```

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Home page: search, the library, live generation |
| GET | `/guides/{slug}` | A guide's permanent page |
| GET | `/guides/{slug}.md` · `/guides/{slug}.json` | Markdown and JSON exports |
| POST | `/guides/api_selectall` · `/guides/api_select` | JSON API: list guides, get one guide |
| POST | `/generate/api_start` | Start a live research run |
| GET | `/generate/{run_id}` · `/generate/{run_id}/events` | Live run page and its SSE progress stream |
| POST | `/chat/api_ask` | Ask AI about one guide (streamed) |
| GET | `/method` · `/health` | How guides are made and checked; health check |

Interactive API docs are at `/docs` in development and turned off in production.

## Project structure

```
app/
  main.py                  # create_app(): middleware, security headers, routers, error handlers
  config/settings.py       # the only place that reads environment variables
  core/http/               # ApiError, ApiResponse, exception handlers
  database/                # Postgres pool and SQL migrations
  helpers/                 # URL safety, slugs, rate limiting
  utils/llm/               # provider interface plus Anthropic and OpenAI adapters
  modules/
    guides/                # library, guide pages, exports, file and Postgres stores
    generate/              # agent loop, tools, prompts, evidence enforcement, SSE
    chat/                  # Ask AI grounded in one guide
    health/
  templates/  static/      # server-rendered pages and small vanilla JS
data/guides/               # the curated library (JSON)
docs/VERIFICATION.md       # spot-check log
scripts/                   # library builder, Composio refresh, dev server
tests/
```

Each feature module follows the same pattern. `*_router.py` holds thin HTTP handlers that validate input, call one service function and return a response. `*_service.py` holds the business logic and never touches the request or response objects. `*_schemas.py` holds the Pydantic models.

## Security

- **No requests to internal networks (SSRF protection).** Every page the agent fetches goes through [app/helpers/url_safety_helper.py](app/helpers/url_safety_helper.py). It allows only ports 80 and 443, resolves DNS once and connects to that same address, and rejects private, loopback, link-local and IPv4-mapped addresses.
- **Prompt injection:** fetched pages are passed to the model as data and never as instructions.
- **Secrets:** only `settings.py` reads them, they are stored as `SecretStr`, and they never reach templates, logs or responses.
- **Headers:** a strict Content-Security-Policy, `X-Frame-Options: DENY`, `nosniff`, and HSTS in production.
- **Cost limits:** live generation and Ask AI are rate limited per IP, with global hourly and daily caps and a limit on concurrent runs.

## Deploy

The live app runs on a Linux VPS: **Nginx (HTTPS) → uvicorn on 127.0.0.1:8076 under systemd → Supabase**.

- [deploy/composio.service](deploy/composio.service): the systemd unit. It runs a single worker on purpose, because live runs are tracked in memory.
- [deploy/nginx-composio.conf](deploy/nginx-composio.conf): the Nginx site. Response buffering is off so live progress and chat answers stream, and `X-Forwarded-For` is overwritten so the per-IP rate limit can't be dodged.
- HTTPS without a domain: `147-93-27-222.sslip.io` is a free hostname that resolves to the server's IP, so Let's Encrypt (`certbot --nginx`) can issue a certificate.
- Production `.env` sets `APP_ENV=production` and `TRUST_PROXY=true`. Update with `uv sync --frozen --no-dev && systemctl restart composio`.

[render.yaml](render.yaml) is an alternative for Render. Either way, use Supabase for `DATABASE_URL`, so live-generated guides survive restarts.

## Limitations

- The agent doesn't create accounts, sign in, accept terms or submit apps for review. "Tested" covers public endpoints and pages, not the logged-in setup flow.
- Providers rarely publish review times. Estimates from community reports are marked uncertain.
- "Sourced" means a page the model read supports the claim as the model understood it. Only the Gmail guide has been spot-checked against official pages so far, and no guide has had a full human audit.
- Live runs are kept in memory: a restart drops runs that are still in progress (saved guides are kept), and the app runs as a single process.
- Rate limiting is in memory and per IP. It protects against runaway costs, not against determined abuse.
- The provider layer is model-agnostic, but this deployment runs on OpenAI only. The Anthropic (Claude) adapter follows Anthropic's SDK and is wired in, but it hasn't completed a live run, because no working Anthropic key was available during the build.

## What I'd do next

1. **Move run state and rate limits to Redis** so the app can run more than one worker.
2. **Grow the library to about 100 apps** with `scripts.build_library`, starting with the toolkits where Composio has no managed app, and add a human review step before publishing.
3. **Check guides for staleness:** re-run the probes on a schedule and flag a guide when a portal URL, scope rule or review policy changes.
4. **Test the logged-in flow** with sandbox developer accounts, so steps after sign-in can be labeled "tested" too.
5. **Link guides from Composio's docs:** show each toolkit's guide wherever the docs say "bring your own OAuth app".
