---
id: S02
title: Product Analytics and User Tracking
status: Starter
date: 2026-11-09
tags: [analytics, tracking, privacy, frontend, consent]
depends_on: []
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Your analytics vendor, its data region and how it is proxied.
> - Which phase you are in (cookieless now, consent-gated later) and your consent requirements.
> - Your account or organization grouping key.
> - Which elements autocapture may record, and which components must be masked.

# Context

Without behavior analytics, a team cannot tell who signs in, which screens get used, how often people come back, or at what step setup stalls. Error and latency monitoring tells you whether the app works; it says nothing about what people do inside it.

Analytics also carries the most privacy risk of any frontend code. Cookie-based tracking triggers consent obligations in many jurisdictions. Autocapture can record the visible text of whatever a user clicks, including table cells full of customer data. Session replay can record everything on screen. A team that starts with "turn everything on" accumulates compliance debt that is expensive to unwind.

The workable path is to start small and safe: cookieless, identified only after login, a narrow autocapture allowlist, no replay. Richer tracking comes later, behind a real consent gate.

# Decision Drivers

- See real user behavior immediately, without building infrastructure first
- No consent banner required for the first phase
- Per-account visibility matters as much as per-user (B2B products)
- Analytics data must be queryable through an API, not only dashboards
- No end-customer personal data in any captured event
- Ad blockers and third-party cookie restrictions should not distort the numbers

# Decision

Use one hosted product analytics vendor, initialized in cookieless mode, identified after authentication, grouped by account, and proxied through your own domain. Richer tracking waits for a consent gate.

## Phase 1: cookieless analytics

- SDK persistence is in-memory: no cookies, no local storage, so no consent banner is triggered.
- Person profiles only for identified users. Anonymous traffic (e.g. the login page) is captured as patterns, not persistent identities.
- Pageviews and page leaves are automatic.
- Autocapture is limited by an element allowlist (e.g. `button`, `a`, `input`, `select`, `textarea`). Never blanket autocapture.
- Session replay is off.
- Ingest goes through a server-side proxy on your own domain, so requests are first-party.

Trade-off: a full page reload starts a new anonymous session until identify runs again; there is no cross-session anonymous tracking. Acceptable for a first phase.

## Identity

After your auth provider confirms the session:

```typescript
analytics.identify(userId, { email, name })   // userId = auth provider's stable id
analytics.group('account', accountId, { name: accountName })
```

On sign-out, call the SDK's reset so the next user on the same browser does not inherit the identity.

## Phase 2: consent-gated tracking (when needed)

Prerequisites: a consent mechanism (modal, withdrawal link, recorded consent version). Where the law requires consent for a kind of capture, nothing of that kind is captured before consent is recorded. Then:

- Switch to cookie or local-storage persistence, opted out by default until consent.
- Add a backend SDK for server-side business events.
- Add a scrubbing hook before send, reusing the backend log scrubber's rules.
- Session replay only with all inputs masked and data-bearing components excluded, after a separate risk review.

## Attribution

- Store the campaign that first brought a user exactly once, and never replace it. Later campaigns can be recovered from the event history at any time, but once the earliest one is overwritten it is gone for good.
- Campaign values arrive in the URL, so anyone can put anything in them. Treat them as untrusted: limit how long they can be, and escape them on every internal screen that shows them.

## Credentials

The public ingest key (embedded in the frontend) and any query API key held by your team are different credentials and never interchangeable. Use one analytics project per environment so staging traffic never pollutes production numbers.

# Alternatives Considered

## Self-hosted analytics
- Pros: full data control.
- Cons: servers, upgrades, backups and scaling all become your team's job, and a small team cannot spare that time.
- Why rejected: revisit only if contracts demand it.

## Aggregate-only cookieless analytics
- Pros: simple, privacy-friendly.
- Cons: totals only; you cannot follow one user, build a step-by-step funnel, or break numbers down by clinic account.
- Why rejected: insufficient for in-app product questions.

## Marketing-oriented web analytics inside the app
- Pros: free, familiar.
- Cons: depends on cookies, samples busy periods, has no notion of an account, and its funnels are thin.
- Why rejected: built for marketing sites, not authenticated products. Fine on the marketing site.

# Consequences

**Positive:**
- Immediate visibility with no consent friction and no compliance debt.
- First-party proxy keeps numbers closer to reality.
- Queryable from day one.

**Negative:**
- Cookieless mode loses cross-session anonymous continuity.
- Phase 2 requires real consent work before any cookie-based feature.

# Agent Rules

- RULE: Initialize the analytics SDK with in-memory persistence until a consent gate exists. Switching to cookie persistence is blocked on that gate
- RULE: NEVER turn off the allowlist that limits autocapture to named elements; capturing everything records on-screen text, customer data included
- RULE: NEVER switch session replay on before this ADR is amended and a risk review is complete. Once it is on, every input and every component that displays data is masked
- RULE: A new component that displays customer or user content gets the masking marker when it is created
- RULE: `identify()` uses the auth provider's stable user id; email and name are person properties only
- RULE: Call `group()` with the account id after identify, and the SDK reset on sign-out
- RULE: Send analytics through the first-party proxy; never point the SDK at the vendor host directly
- RULE: Record the first campaign once and never replace it. Limit the length of campaign values and escape them anywhere they are displayed
- RULE: Where the law requires consent for a capture, capture nothing of that kind until consent is recorded
- RULE: The public ingest key and any key that can query or administer analytics are never the same key; each environment has its own analytics project

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Vendor: e.g. your analytics vendor (hosted), data region chosen to match your customers.
- Frontend: e.g. Next.js/React; an `AnalyticsProvider` placed inside the auth provider so it can identify.
- Proxy: e.g. a first-party proxy route such as `/t/*` (a Next.js route or rewrite) forwarding to the vendor.
- Env vars: e.g. one public, build-time env var holding the ingest key, set per environment.
- Grouping key: e.g. `account_id` or `workspace_id`.
- Masking marker: e.g. a `data-analytics-mask` attribute on content renderers.
