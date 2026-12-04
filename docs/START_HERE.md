# Start here: a 10-minute tour of OAuth Pathfinder

OAuth Pathfinder answers the question a developer has before connecting an app to their agent: **"Do I need my own OAuth app here, and is that an hour of work or weeks of waiting?"** Look up an app to get a shareable guide. Type an app that isn't in the library, and an agent researches it live.

This page walks you through it in about 10 minutes and shows where to look for each thing the brief asks for.

## The model behind every guide

Three things are easy to mix up, and the guide keeps them apart:

| | What it is | Where the work is |
|---|---|---|
| **Provider OAuth app** | Your app registered with Google, Slack, Shopify and so on: client ID, secret, redirect URI, scopes | Registration is quick. **Review and verification** are where the weeks go. |
| **Auth config** (Composio) | Holds that client ID, secret and scopes for one toolkit | Must match the provider app exactly, especially the redirect URI |
| **Connected account** | One per end user, created when they approve the consent screen | Users reconnect if you switch OAuth apps, because tokens belong to the client ID that issued them |

Composio already runs managed OAuth apps for about 139 toolkits, so many developers can start today. About 548 toolkits need your own app, and teams often move off the managed app for their own branding, scopes or rate limits. **So the first thing each guide tells you is whether Composio has a managed app**, followed by what it takes to register and get approval for your own.

## The tour

**1. The library** ([home page](https://147-93-27-222.sslip.io/)). Each card shows **hands-on time** and **wait for review** separately, because they block a launch in different ways: one is your effort, the other is calendar time you can't speed up. The sidebar groups apps by difficulty.

**2. A hard case: [Gmail](https://147-93-27-222.sslip.io/guides/gmail).** Things to look at:
- **The verdict strip:** difficulty, hands-on time, wait for review, how soon you can connect a test account, and how many claims are tested, sourced or uncertain.
- **The Composio box**, filled in from Composio's own API: managed app or not, the auth methods, the exact fields Composio's auth config asks for, and the redirect URI with a **Copy** button.
- **Steps** as short bullets, each with a **deep link** to the exact page. Each step is labeled *Agent can do this*, *You do this* or *Agent helps, you finish*. Links the agent actually opened are marked **checked**.
- **Approval, Blockers** (each with a way forward), **Nuances**, and **Agent vs. you**.
- At the bottom: **Spot check** (what a separate verification pass confirmed and corrected) and **How this guide was researched** (every check the agent ran, every source, and the full log).

**3. Compare it with an easy case and a bring-your-own case.** [GitHub](https://147-93-27-222.sslip.io/guides/github) is self-serve in minutes. [Shopify](https://147-93-27-222.sslip.io/guides/shopify) has no Composio-managed app, so you must register your own. The structure stays the same while the answers change.

**4. Ask AI.** On any guide, click **Ask AI about {app}** at the bottom right (or press Ctrl+I). Try *"What could get my app rejected?"* or *"I only need to send email. How long until I can launch?"* Answers come only from that guide, cite step numbers and sources, and say so when the guide doesn't cover something.

**5. Live generation, the key flow.** On the [home page](https://147-93-27-222.sslip.io/#generate), type any app name or website that isn't in the library. You'll watch the agent work in real time:
- **Search:** the model's built-in web search, aimed at the provider's official docs.
- **Read:** pages it fetched, with status codes.
- **Pass / Fail:** checks it ran itself: portal URLs (including whether they need a login), the provider's OAuth discovery document, an authorize request with a fake client ID, and Composio's toolkit API.

After 1-3 minutes the guide is saved and gets a permanent link. Apps already in the library open immediately. Live runs are limited per IP to keep model costs bounded.

If you'd like suggestions, these providers have very different approval paths: **Spotify** (development-mode user limits), **Dropbox** (development vs. production status), **Discord** (bot verification as you grow), **QuickBooks** (production keys) and **Salesforce** (connected apps and AppExchange review). [Xero](https://147-93-27-222.sslip.io/guides/xero) shows the result of one live run.

**6. Share it.** Each guide has **Copy link**, a **Markdown** export for tickets, PRs and docs, and **JSON for agents**, so an agent builder's own agent can read the guide.

**7. The [Method](https://147-93-27-222.sslip.io/method) page** explains how guides are made, what each evidence label means, and the limits.

## How to read the labels

| Label | Meaning |
|---|---|
| **Tested** | One of the agent's own probes ran during research and supports the claim. The check ID links to the result. |
| **Sourced** | A page the agent actually read, or a search result it actually got, supports the claim. The link is shown. |
| **Uncertain** | Not confirmed (for example, a review time reported only by the community). Check it before you rely on it. |
| *checked* / *unverified* link | The agent opened this link during research / it only suggested it. |
| "Code downgraded N claims" | After the model wrote the guide, code found citations to pages or checks the run never saw, removed them, and lowered the label. |

## Where to look for what you're evaluating

| What the brief asks | Where it shows up |
|---|---|
| **Understanding the developer's problem** | Every guide leads with *hands-on time vs. wait for review* and *Composio-managed or bring your own*, the two questions that decide a launch plan. The model above is applied in every guide's Composio steps. |
| **Useful guidance** | Steps are actions with deep links. Blockers come with a way forward. The chat answers follow-up questions. Exports make a guide easy to share. |
| **Sound judgment about evidence** | Evidence labels are **enforced by code**, not left to the model. Uncertain claims stay visible. The [verification log](https://github.com/Dipak703/compoiso_task/blob/main/docs/VERIFICATION.md) shows a case where my own checker was wrong and the cited source proved the guide right. |
| **Thoughtful use of agents** | The agent attempts what's safe (live checks, discovery documents, authorize probes, Composio's API), and those results are what "tested" means. Steps that need a human are labeled honestly. One provider interface runs Claude or OpenAI. |

## What it doesn't do

- It doesn't sign up, sign in, accept terms or submit apps for review. "Tested" covers public endpoints and pages, not the logged-in setup flow.
- Providers rarely publish review times. Estimates that come from community reports are labeled uncertain.
- The library has 7 curated guides plus live generation, by design: a few varied, well-researched apps. The same builder script can grow it toward 100.

Setup, architecture, tests and next steps are in the [README](https://github.com/Dipak703/compoiso_task#readme).
