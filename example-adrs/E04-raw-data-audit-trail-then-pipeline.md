---
id: E04
title: Raw Data Audit Trail, Then Pipeline Stages
status: Accepted
date: 2026-11-09
tags: [data-pipeline, raw-storage, idempotency]
---

> **What this example teaches**
> - The core rule for any app that ingests external data: store the raw response first, transform second.
> - How a layer table ("may read / may write") makes architecture checkable by an agent.
> - Dedup on content, not filename, so re-fetches and re-runs are harmless.
>
> Adapted and shortened from a production SaaS ADR.

# Context

Most outside data reaches the app as webhooks followed by API calls: the calendar provider posts a
change notification and the app then asks its API for the changed events; the payment processor
posts payment and refund events; the SMS provider posts delivery receipts. The one file-based feed
is the payment processor's daily payout and dispute files. All of it is turned into scheduling and
billing tables. External data changes after the fact. Transform logic changes too, as we learn.

If API responses went straight into database tables, every transform bug would require
re-calling the API (slow, rate limited, and older data may no longer be available), and there
would be no record of what the source actually sent.

# Decision Drivers

- An immutable record of what the source returned, minus only the unneeded fields dropped under "Raw first,
  transform second"
- Reprocess history after a transform fix without re-calling the API
- Every stage safe to re-run: no duplicates, no lost updates
- Fetch code and transform code can change independently
- Works offline in local dev (an object-storage emulator) and on your cloud provider's object storage

# Decision

Data flows through layers. Each layer knows only its neighbors.

```
Webhook / daily file / manual -> Receiver and fetcher -> Raw store -> Normalizer -> Database -> API
```

| Layer | May read | May write |
|---|---|---|
| Webhook receiver and file fetcher | Incoming webhook bodies, vendor APIs and the daily file drop, its own sync cursors | Raw store (new objects only), its sync cursors, a "normalize this" job |
| Raw store | Nothing; it is storage | Nothing; it only receives new objects |
| Normalizer | Raw store, the tables it owns, reference tables | The tables it owns, their content-hash ledger |
| Database | Nothing outside itself | Nothing outside itself; enforces constraints and row-level security |
| API | Application tables, the caller's auth context | Staff-owned tables only, never raw objects or normalizer-owned tables |

No layer outside the receiver and fetcher holds vendor credentials or calls a vendor.

## Raw first, transform second

- Every response is written to raw storage, append-only, before any transformation.
- Filenames are self-describing (source, endpoint, date, request id) so nobody opens a file to
  learn what it is.
- Fields the app does not need (for example free-text notes in a calendar payload) are dropped
  before the write (see E03). Raw storage therefore holds the source response minus those fields.
  Dropping them is the only thing allowed to touch the payload before it is stored.

## Transforms are re-runnable from raw

Any table the pipeline owns can be rebuilt by re-running its stage over raw storage. When
transform logic changes, re-run the stage over history; never re-fetch from the source just to
fix a transform.

## Dedup on content, not filename

Each ingest records a hash of the object's content. An object whose content was already processed
is skipped, whatever it is named. The hash covers only what the source sent: fields we add, such
as fetch time or request id, live in object metadata, not in the hashed body.

Row upserts update changed rows. For a record the source can later change (an appointment moved,
a refund added), an insert that ignores conflicts leaves the old values in place and reports
success, so it is only for records that never change once written.

# Alternatives Considered

## Insert API responses directly into the database

- Pros: simpler, faster to first data
- Cons: no audit trail; every fix needs a re-fetch; source retention limits mean some history is gone
- Why rejected: reprocessing from raw files is the main recovery tool

## Streaming (queues, events)

- Pros: fresher data
- Cons: much more infrastructure
- Why rejected: payout files arrive daily and calendar changes arrive by webhook into the same
  raw-first path; streaming infrastructure adds nothing at this volume

# Consequences

**Positive**
- Any pipeline table can be rebuilt from raw files after a bug fix
- Re-runs are safe; overlapping fetch windows are harmless
- Fetch and transform code evolve independently

**Negative**
- More modules than a direct-insert design
- Raw storage grows forever unless a retention policy is set

# Agent Rules

- RULE: Every external API response is written to raw storage BEFORE any transformation. <!-- CRITICAL -->
- RULE: Raw files are append-only. Never overwrite or edit one.
- RULE: Webhook receivers and fetchers MUST NOT import pipeline code or know business tables. Pipeline code MUST NOT call external APIs; it reads raw storage only.
- RULE: Every pipeline stage can be re-run from raw storage with the same result. A fix to transform logic is applied by re-running, not by re-fetching.
- RULE: Dedup by content hash, never by filename. Fields we add at fetch time (fetch time, request id) are stored as object metadata and are never part of the hashed body.
- RULE: Upserts into mutable tables update changed rows. `DO NOTHING` only for truly immutable tables.
- RULE: When the source omits a value, write NULL and let every reader treat it as unknown. Do not fill the gap with a default, a guess or a value copied from a neighboring row.

# Generated Skills

- `/add-import-step`: new import step checklist (reads raw storage only, content dedup, update-on-change upsert, re-run test).

(Summary only. The full declaration is a `### /add-import-step` heading followed by numbered steps; see E01 for the shape.)
