---
id: E05
title: Third-Party API Behind Ports and Adapters
status: Accepted
date: 2026-11-09
tags: [architecture, ports-and-adapters, integrations, testing]
---

> **What this example teaches**
> - Ports and adapters (hexagonal architecture) around a third-party SDK: one directory may import it, nothing else.
> - A canonical result type so every caller handles one shape, including a sync that stopped partway.
> - Contract tests against recorded fixtures, so the vendor's real behavior is pinned without live credentials.
> - How to grant one shared-module exception (a pure `Money` type) with a written boundary, so it does not become a pattern.
>
> Adapted and shortened from a production SaaS ADR.
> Names here (`integrations/calendar/`, `VendorPort`, `SyncBatch`) are illustrative. Use your own.

# Context

The app talks to a calendar provider API (events, free/busy, change notifications), to a payment
processor (payouts, disputes) and to an SMS provider (reminder sends and their cost). Three parts of the app need calendar data: the webhook handler,
the scheduled resync job and the availability endpoint. Suppose each called the provider's SDK
directly and mapped vendor event objects in its own way. A change in how the provider represents
all-day events would then need three matching fixes, and tests could only run by mocking the
SDK's internals.

# Decision Drivers

- The app must be testable without live vendor credentials
- The vendor SDK is outside our control: a new release may break us, and we may switch to another
- Every paged vendor read returns one result shape, so storage and sync code have one contract
- Resilience (retry, circuit breaker, rate limiting; see E06) applied uniformly, not per call site

# Decision

Put an abstract **port** per vendor capability in `integrations/{vendor}/ports/` and a concrete
**adapter** per port in `integrations/{vendor}/adapters/{sdk}/`. Only adapters import the SDK.
A factory returns adapters typed as their port.

```
sync jobs / endpoints  ->  CalendarPort (abstract)  <-  SdkCalendarAdapter (imports the SDK)
                                                    <-  FakeCalendarAdapter (tests)
```

## Port shape

```ts
export abstract class VendorPort {
  abstract readonly circuitName: string;   // names this port's breaker and limiter state (E06)
}

export interface TimeWindow { from: Date; to: Date }

export abstract class CalendarPort extends VendorPort {
  readonly circuitName = "calendar";
  abstract getFreeBusy(calendarId: string, window: TimeWindow): Promise<BusyBlock[]>;
  abstract readChanges(calendarId: string, window: TimeWindow): Promise<SyncBatch<CalendarChange>>;
}
```

## One canonical result type for anything that pages

```ts
export interface SyncBatch<T> {
  records: T[];            // mapped to the app's own types
  payloads: unknown[];     // raw response bodies, written to raw storage (E04)
  complete: boolean;       // false when paging stopped early on an error
  resumeCursor?: string;   // where the next run picks up when complete is false
}
```

Callers never see vendor types. An incomplete batch is kept, not thrown away: the caller stores
what arrived, records `resumeCursor`, and the next run continues from there.

## Contract tests against recorded fixtures

Each adapter has tests that replay recorded vendor responses (secrets and personal data removed)
and assert the mapping to the app's types. When the vendor does something undocumented (an
attendee list that is sometimes absent, a recurring event whose exceptions arrive on a later
page), add a fixture that reproduces it and a test that pins the behavior. The next adapter
author inherits the lesson.

## Adapters are swappable

Replacing the SDK, or calling the HTTP API directly, means writing a new adapter that passes the
same contract tests. Nothing outside `adapters/` changes.

## The one shared module

Vendor directories do not import each other. One module is the written exception:
`integrations/shared/money.ts`, which defines the `Money` value type.

```ts
export interface Money {
  amountMinor: bigint;   // integer amount in the currency's smallest unit (cents for USD)
  currency: string;      // ISO 4217 code, e.g. "USD"
}
```

The payment processor reports payouts, fees and refunds as integers in minor units with a currency
code; the SMS provider reports what each reminder message cost. Both adapters return `Money`, so
billing code adds them without converting, and two slightly different money shapes cannot appear.
The module holds the type and a few pure helpers (add, compare, format): it imports no SDK,
performs no I/O and holds no vendor types. Anything else that two vendors seem to share gets its
own case written into this section before it is built; looking like `Money` is not a case.

Credentials and app registration belong in their own integration ADR.

# Alternatives Considered

## Generate a typed client from the vendor's API spec and call it from sync code

- Pros: types follow the vendor automatically; no hand-written SDK wrapper
- Cons: the generated types are the vendor's types, so they spread through sync jobs and
  endpoints; there is still no seam for a fake and no shared answer for a sync that stops partway
- Why rejected: it solves typing, not coupling. A generated client is a fine thing to call from
  inside an adapter

## Record and replay HTTP traffic in every test instead of using fakes

- Pros: no port layer; tests exercise the real SDK
- Cons: every test of a sync job or endpoint needs recorded traffic, and those recordings break
  whenever request details change, even when behavior did not
- Why rejected: recordings are kept where they pay off, in the adapter's own contract tests;
  everything above the port uses a fake

# Consequences

**Positive**
- Sync code imports ports only; swapping the SDK touches `adapters/` only
- Fake adapters make the whole pipeline testable offline
- Resilience decorators work identically on every adapter

**Negative**
- One more layer to read when tracing a call
- Recorded fixtures go stale if the vendor changes; refresh them deliberately

# Agent Rules

- RULE: Code outside `integrations/{vendor}/adapters/` MUST NOT import the vendor SDK, and one vendor's directory never imports another's. The only shared module is `integrations/shared/money.ts` (the `Money` type: minor-unit amount plus currency code, no SDK import, no I/O); a second one needs its own written case in this ADR first.
- RULE: A new vendor capability gets a port extending `VendorPort` plus an adapter and a fake.
- RULE: Each port sets `circuitName`, and the resilience layer (E06) stores its breaker and limiter state under that name.
- RULE: A port method that pages returns `SyncBatch`, not a result shape of its own, and no vendor type is visible outside the adapter.
- RULE: Callers type against the port, never the concrete adapter.
- RULE: When paging fails after retries, return a `SyncBatch` with `complete: false`, the records already fetched and a `resumeCursor`. Never discard what arrived.
- RULE: Every adapter has contract tests over recorded fixtures. A newly discovered vendor quirk gets a fixture and a test in the same change as the fix.
- RULE: Tests use fakes and fixtures, never live vendor credentials.

# Generated Skills

- `/add-vendor-port`: port file, adapter file, factory accessor, resilience decorators, fake, fixture-based contract tests.

(Summary only. The full declaration is a `### /add-vendor-port` heading followed by numbered steps; see E01 for the shape.)
