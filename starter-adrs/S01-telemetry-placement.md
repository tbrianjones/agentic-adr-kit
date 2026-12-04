---
id: S01
title: Telemetry Placement and Source of Truth
status: Starter
date: 2026-11-09
tags: [telemetry, analytics, observability, reporting, metrics]
depends_on: []
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - The source-of-truth table: one row per question class, naming the systems you actually run.
> - The list of sanctioned "funnel join" events (start empty).
> - Your PII classes: who your end customers are and what counts as their personal data.
> - Where new events are registered (the allowlist file, schema file and generated doc in your repo).

# Context

A product accumulates places that hold telemetry: the application database, the cloud provider's logs and metrics, a product analytics vendor, the analytics on the public booking pages, the SMS and email provider's delivery feed, and usually a billing dashboard. Each arrived for a sensible reason. None of them came with a note saying which questions it answers.

Take a scheduling and billing product for small clinics. Without that note, things like this happen:

- **Two definitions of a signup.** The marketing site's analytics counts a signup when a clinic owner submits the trial form; the app counts one only when the first provider calendar is connected. The weekly growth email quotes one number and the board deck quotes the other.
- **Delivery receipts nobody reads.** The SMS and email provider can report which reminders arrived, but the app never subscribed to its delivery receipts, so no-show analysis has no delivery data to work from.
- **A dashboard that invents revenue.** A chart sums `booking_created` events times the appointment price, so a booking that is later cancelled or refunded still counts as money the clinic earned.
- **Staff and patients in one id space.** Front-desk staff and the people booking appointments are both sent to analytics under the same kind of id, so "active users" mixes clinic employees with members of the public.

Overlap between tools costs little. Not knowing which tool to trust costs a lot: whoever has to guess picks a number that looks authoritative and is wrong, and a wrong number gets acted on where a missing one would have been questioned.

# Decision Drivers

- Every reported number must have exactly one owning system
- History matters: a question about last quarter must be answerable today
- Telemetry must never carry end-customer personal data or user content
- Adding a new event should be a deliberate, reviewable act, not a side effect
- Vendor retention windows are not an archive
- The design must not depend on consolidating onto one tool

# Decision

Assign one source of truth per question class, prefer durable state over events, and make every new event a deliberate, registered act.

## 1. One source of truth per question

The system named in a row is where the reported figure comes from. Other tools can be used to sanity-check that figure, but their own figure is never the one reported.

| Question the clinic business asks | Source of truth (example) | Why this system |
|---|---|---|
| Is the booking API healthy: error rate, latency, rejected or failing webhook calls | Cloud logs and metrics | Per-request detail at a volume and variety that analytics should never carry |
| What did a payout contain: which payments, refunds and fees it settles | Application database (`payouts`, `payments`, `refunds`), loaded from the processor's daily payout file | The payout file is the settlement record, and the stored rows outlive the processor's dashboard |
| How many appointments were booked, rescheduled, cancelled or missed | Application database (`appointments`) | Each appointment is a row with its current status, so any past period can be counted again |
| Which reminders were delivered, bounced or opted out | A first-party `reminder_deliveries` table written by the SMS and email provider's receipt webhooks | The provider's own event history expires (retention is set by the provider; write yours here) |
| Where the patient booking flow loses people: link opened, slot picked, booking confirmed | Product analytics vendor | Someone who leaves halfway creates no row, so only events can show the drop |
| Which clinics are on trial, have a calendar connected, or are paying | Application database (`accounts`, `subscriptions`, `calendar_connections`) | Stored state answers this for any date without new instrumentation |
| Which in-app features front-desk staff actually use | Product analytics vendor | Opening a screen or clicking a control changes no record |
| Which channel sent a clinic owner to the trial form | Web analytics on the marketing pages | Linked to ad platforms and search consoles out of the box |
| Patient names, contact details, appointment notes | Application database only | Never a telemetry question; this data stays in the database |

## 2. Prefer state over events

For anything the database can answer, read the database. Events only start counting on the day you add them. Stored rows can answer questions about the past.

Events are justified only where state does not persist:

- Anything that happens before an account exists, such as a visit to the pricing page
- A person leaving partway through a flow, which writes nothing anywhere
- Actions that leave stored data unchanged, such as opening a panel or closing a tip

**The narrow exception: a funnel join.** In the patient booking funnel (booking link opened, slot picked, booking confirmed), the first two steps exist only as events while a confirmed booking is already an `appointments` row, so one `booking_confirmed` event is justified to give the funnel its last step. Claim this exception only when you can name the funnel and the event-only steps beside the stored fact.

When analytics holds a copy of a database fact so funnels can use it, totals still come from the database. Invoices, billing and money reconciliation never read the analytics copy.

## 3. Identity

- Analytics identity is a stable user id from your auth provider, never an email. Email and name are person properties.
- Tenant-scoped metrics group by `account_id`. A report states whether it counts clinics, staff users or patients.
- Staff users and patients are separate identity spaces with separate id prefixes; patient-facing surfaces never share an analytics id with staff.
- Before signup, a surface may know only a person's email. Store it as it is and link identities when you analyze (from the marketing email, to the login email, to the user id) instead of imposing a single id scheme up front.
- Campaign parameters are captured on first load, persisted client-side across the auth redirect, and attached when identity is known.

## 4. Personal data regimes

| Data class | Rule |
|---|---|
| End-customer personal data (your customers' customers, e.g. a clinic's patients: names, contact details, appointment details) | Never in any log, event, report or model call |
| First-party account identity (your own users' names and emails) | Permitted in reports your own team uses, as your privacy policy allows; kept out of anything sent outside the company or shown to customers |

A field that is forbidden in logs is forbidden in every other output too: events, reports, exports and model calls.

## 5. Adding an event is deliberate

1. Check section 2. Most proposed events are answerable from the database.
2. Add the event to the allowlist and give it a typed schema (metadata only: ids, counts, durations, outcomes).
3. Regenerate the events doc from the schema and commit all of them together.
4. Frontend events go through one module; lint blocks direct vendor calls elsewhere.

## 6. Durable retention is ours

Any metric you intend to trend over quarters needs a first-party durable store. Vendor retention, sampling and lag make them unsuitable as archives.

# Alternatives Considered

## Consolidate onto one tool
- Pros: one place to look, one bill.
- Cons: loses capabilities each tool has alone (ad linkage, event-level queries, durable state).
- Why rejected: overlap between tools is cheap once every question has a named owner; the expensive part is not knowing which one to trust.

## Event-source everything
- Pros: one uniform model, easy funnels.
- Cons: no history before the event existed, duplicates facts the database holds, more personal data surface.
- Why rejected: state already answers most questions retroactively and for free.

# Consequences

**Positive:**
- Whoever builds a report knows, without guessing, which system's number to use.
- Fewer events, smaller personal-data surface, less instrumentation to maintain.

**Negative:**
- The tools will still disagree with each other. This ADR does not reconcile them; it makes one of them authoritative per question, so a report shows that system's figure and never sets two figures side by side as if the gap meant something.
- Linking pre-signup and post-signup identities at analysis time works only as well as people use the same email address in both places.

# Agent Rules

- RULE: Any reported number names its owning system from the section 1 table. If a question fits no row, say so instead of picking a system
- RULE: When a stored row already records a fact, measure it from the database and do not add an event that duplicates it
- RULE: Invoke the funnel-join exception only by naming the funnel and its event-only neighbor stages
- RULE: Reported totals, billing and reconciliation come from the owning system, never from an analytics rollup copy
- RULE: NEVER put end-customer personal data or user content in any log, event, report or model call
- RULE: Every new analytics event needs an allowlist entry, a typed metadata-only schema and a regenerated events doc, in one commit
- RULE: Frontend events go through the single telemetry module; never call the analytics SDK directly
- RULE: Identify users by the auth provider's stable user id, never by email
- RULE: Keep staff identities and end-customer (patient-facing) identities in separate id spaces; never count them together as one user population
- RULE: Persist campaign parameters across the auth redirect and attach them at identify time
- RULE: A trend that spans quarters must come from a store that keeps data at least that long, never from a vendor with shorter retention
- RULE: The organization owns every telemetry account, project and webhook endpoint

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Application database: e.g. Postgres; state tables such as accounts, subscriptions, connected data sources.
- Product analytics: e.g. your analytics vendor, via a server-side proxy on your own domain.
- Web analytics: e.g. the marketing site's analytics tool, if separate.
- Operational telemetry: e.g. your cloud provider's logs and metrics, fed by structured JSON logs.
- Event registry: e.g. `src/telemetry/allowlist.ts` plus `src/telemetry/schemas.ts`; generated doc at `docs/telemetry/EVENTS.md`.
- Frontend chokepoint: e.g. `src/analytics/track.ts`, enforced by an ESLint `no-restricted-imports` rule.
