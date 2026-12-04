---
id: E02
title: Frontend Tech Stack and the Chosen Tools Table
status: Accepted
date: 2026-11-09
tags: [frontend, nextjs, react, tailwind, dependencies, chosen-tools]
---

> **What this example teaches**
> - How to write a stack ADR that is honest about gaps ("no accessibility audit yet") instead of pretending every pattern is settled.
> - The "one tool per category" Chosen Tools table: the single place an agent checks before adding a library.
> - How to grant a narrow exception (one library, one use) without opening the door to a second one.
> - Why "Ask First" for new dependencies needs a written home, so approvals are recorded, not remembered.
>
> Adapted and shortened from a production SaaS ADR.
> Library slots below are written generically ("one chart library"). Put your own choices in them.

# Context

The app needs a web frontend with dense data tables, charts and forms, talking to an
authenticated backend API. The framework itself is a mainstream pick. How we build forms, where
types live and how large a component may grow have not been settled yet. This ADR lists the
settled choices and calls the unsettled ones out by name.

Without a written list of chosen libraries, agents add a second charting library, a second icon
set or a form library whenever a task seems to want one. Each addition is reasonable alone; together
they produce a bundle nobody chose.

# Decision Drivers

- Strong ecosystem and good integration with the auth provider
- Data-heavy UI: tables, charts, forms
- Simplicity over sophistication while frontend patterns are still settling
- One answer per category, so agents do not reinvent the choice per task
- New dependencies are a human decision, recorded where agents will see it

# Decision

Use **Next.js (App Router) + React + TypeScript (strict) + Tailwind CSS**. Authenticated calls go
through one hook, `useApi()`, which adds the signed-in user's credentials to each request and
holds requests back until the session has finished loading. `package.json` is the source
of truth for exact versions; this ADR names majors only, so it does not go stale on every bump.

## Chosen Tools (one tool per category)

This table also lives in the root `AGENTS.md`. Before proposing a library, an agent checks it.
A category already filled means "use that one". A new row is an Ask First decision.

| Category | Tool | Notes |
|---|---|---|
| Framework | Next.js (App Router) + React | TypeScript strict mode |
| Styling | Tailwind utility classes | No CSS modules, no CSS-in-JS |
| Icons | One icon package (name yours) | No second icon set |
| Charts | One chart library (name yours) | Wrap in a responsive container; load with `next/dynamic` |
| API client | `useApi()` hook | Components never call `fetch` themselves; wait for the hook's ready flag |
| Forms | Plain `useState` | No form library until a deliberate decision |
| Data caching | None (fetch + state) | No caching library until a deliberate decision |
| Unit tests | One test runner (name yours) | No second test runner |
| Browser e2e | One browser test tool (name yours) | |

## Narrow exceptions are written down, with scope

Two patterns worth copying:

- **A third-party calendar grid, schedule page only.** The provider schedule page shows a week of
  appointments per room, with overlapping bookings side by side and a now-line that moves. One
  calendar grid component is approved for that page and nothing else. It is themed with Tailwind
  classes passed in as props, and it gets its data from `useApi()` like any other page. If the
  reports page or the patient booking page later wants a calendar view, that is a separate
  request.
- **One runtime color per clinic.** Each clinic picks an accent color for its public booking page.
  Tailwind cannot know that color at build time, so the booking page root sets one CSS custom
  property, `--clinic-accent`, inline from the account's settings, and components read it through
  an arbitrary value such as `bg-[var(--clinic-accent)]`. This is the only runtime theme value;
  no other page sets custom properties from data.

What keeps these from spreading is the written scope. Widening one, or adding a third, goes
through Ask First and an edit to this ADR; "it is a lot like the calendar case" is not approval.

## Gaps and future work (stated, not hidden)

| Area | Today | Future direction |
|---|---|---|
| Accessibility | No audit yet; keyboard use of the schedule untested | Run an audit, fix the booking flow first |
| Time zones | Each page formats appointment times its own way | One shared helper that always shows the clinic's zone |
| Front desk offline | A dropped connection blanks the check-in screen | Decide whether a read-only offline view is worth it |
| Invoice printing | Browser default print; tables split across pages | Print styles for the invoice page |

# Alternatives Considered

## Another framework

- Pros: each has strengths
- Cons: fewer ready-made components and examples to draw on, and the auth provider's SDK
  supported them less well when this was decided
- Why rejected: no reason to deviate from the default

## CSS Modules or CSS-in-JS

- Pros: scoped styles
- Cons: developers and agents would have two ways to style a component, and the build gets slower
- Why rejected: Tailwind covers the need with one mental model

## Adopting a caching/data library now

- Pros: caching, deduplication, retries
- Cons: adds a layer people must learn while basic fetching still differs from page to page
- Why rejected for now: listed as a gap; revisit when duplicate fetches become a measured problem

# Consequences

**Positive**
- Agents have one table to check before adding a dependency
- Styling and icons stay consistent across pages
- Gaps are visible, so nobody mistakes "ad hoc" for "decided"

**Negative**
- Large components with many state hooks while forms have no chosen library
- The Chosen Tools table must be updated in the same change that adds a tool

# Agent Rules

- RULE: Before adding any library, check the Chosen Tools table. If the category is filled, use that tool. A new library is Ask First; never add one on your own.
- RULE: When a new tool is approved, add it to the Chosen Tools table in both this ADR and the root `AGENTS.md` in the same change, with its scope.
- RULE: A narrowly approved library is used only within its written scope. Any further use needs its own approval.
- RULE: Tailwind utility classes only, apart from the `--clinic-accent` property on the booking page root. Use `style={}` only when a value is calculated at runtime (a width or offset derived from props, for example), and add a comment explaining it.
- RULE: Icons come from the one chosen icon package only.
- RULE: Charts use the one chosen chart library only, loaded with `next/dynamic` and `ssr: false`.
- RULE: All authenticated API calls go through `useApi()`; do not fetch until the hook says the session has loaded.
- RULE: Add `"use client"` to any component using hooks, state or browser APIs.
- RULE: Public env vars (the ones the framework inlines into the browser bundle) are readable by every visitor. Secrets never go in one.
- RULE: Do not introduce a form library or a data-caching library without explicit approval; their absence from the Chosen Tools table is deliberate, not an oversight.

# Generated Skills

- `/add-frontend-page`: page template (layout wrapper, a wait-for-session check before the first fetch, loading/empty/error states).

(Summary only. The full declaration is a `### /add-frontend-page` heading followed by numbered steps; see E01 for the shape.)
