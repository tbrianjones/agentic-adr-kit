---
id: E01
title: Postgres Data Architecture and Schema Discipline
status: Accepted
date: 2026-11-09
tags: [database, postgres, migrations, schema, data-architecture]
---

> **What this example teaches**
> - How a database ADR turns "be careful with schema" into checkable `- RULE:` lines (one linear migration history, no auto-create, destructive-op marker).
> - Why natural keys come from the source system's own identifier, not the most familiar one.
> - How to turn a column-type habit ("text from an outside system gets `TEXT`") into a rule an agent can check.
> - How to separate sync-owned tables from staff-owned tables so a rebuild cannot erase what staff entered.
>
> Adapted and shortened from a production SaaS ADR.
> Migrations are shown as plain SQL; the same rules apply with any migration tool (Drizzle, Prisma, Knex, Flyway).

# Context

The app is a scheduling and billing system for small clinics. It stores providers, locations,
settings and calendar events from a calendar provider API, which notifies the app of changes by
webhook and is then queried for the details. Its other input is a payment processor whose
daily payout and dispute files are the one file-based feed. External sources sometimes exceed their documented
field limits. Staff also add their own data (overrides on busy blocks, labels,
which events to hide) that must survive any resync.

Without a rule, schema changes arrive several ways at once: auto-create on startup, hand-written
SQL, and migrations whose ids are guessed from filenames. Mixed together, they leave each
environment with a slightly different schema.

# Decision Drivers

- One reproducible schema across every environment
- ACID guarantees for transactional data (appointments, invoices, payments, settings)
- External data must never be rejected because our column was narrower than the source
- A full resync must never destroy staff-entered data
- Parallel branches must not produce conflicting migration histories
- Agents must be able to follow the rules without reading the whole ADR

# Decision

Use **PostgreSQL** for all application data. Every schema change goes through the migration tool.
Every tenant-scoped table carries `account_id`, and row-level security enforces it; the details
belong in the tenant-isolation ADR.

## Migrations

- The migration history is one straight line: exactly **one latest migration** at all times,
  never two branches that each claim to be latest.
- New migrations are created by the migration CLI, which assigns the id (a timestamp or a random
  string) and records the parent. Nobody picks an id by hand or works out the parent from the
  newest filename. If a rebase leaves two latest migrations, re-parent the branch's migration
  onto the new latest one before it lands.
- Every transactional migration sets a lock timeout so a migration cannot block live traffic
  indefinitely (the value below is illustrative):

```sql
-- 20261109_add_event_annotation_note.sql
-- SET LOCAL lasts only until the end of the current transaction, so it needs one.
BEGIN;
SET LOCAL lock_timeout = '3s';
ALTER TABLE event_annotations ADD COLUMN note TEXT;
COMMIT;
```

## Destructive changes: expand, deploy, contract

Deploys run migrations first, then roll the app. During the rolling window old code runs against
the new schema. Additive changes are safe. Drops, renames and new NOT NULL constraints are not.

- **Preferred:** expand (add the new thing), deploy, then contract (drop the old thing) in a
  later deploy after old code is drained.
- **Acceptable with consent:** a `-- DESTRUCTIVE-OK: <specific reason>` comment in the migration.
  A lint test reads the forward (upgrade) step of every migration and looks for `DROP TABLE`,
  `DROP COLUMN`, `RENAME`, and `SET NOT NULL` or a new `NOT NULL` column without a default. Any
  match fails the test unless the same file carries the marker with a reason a reviewer can check.
  For example, removing a reminder-template column that no released version of the app reads:

```sql
-- DESTRUCTIVE-OK: reminder_templates.legacy_sms_body has had no reader since the
-- release that moved SMS text into reminder_template_parts; dropped one deploy later.
BEGIN;
SET LOCAL lock_timeout = '3s';
ALTER TABLE reminder_templates DROP COLUMN legacy_sms_body;
COMMIT;
```

## Natural keys come from the source system

Key a table by the source system's own unique identifier, at the grain it reports, not the
identifier that feels most familiar. Here that is `(account_id, external_id)`.

## Who owns each table

Some tables are a cache of an outside system; others hold what clinic staff typed. Only the first
kind may ever be thrown away, so ownership is declared per table.

| Table | Written by | When the calendar reports a change |
|---|---|---|
| `provider_busy_blocks` | Calendar sync: a change webhook names a provider, the sync calls the free/busy API and replaces that provider's rows | That provider's rows are deleted and rewritten in one transaction |
| `busy_block_overrides` | Front-desk staff (mark a block bookable anyway, add a label) | Untouched |

`busy_block_overrides` points at a block through the calendar's own key `(account_id, external_id)`
and deliberately declares no foreign key to `provider_busy_blocks`. With one, the per-provider
delete would either fail or, with `ON DELETE CASCADE`, take every override for that provider with
it. Without one, the rebuild replaces the cache and each override finds its block again by key.

The price of no foreign key is that the database no longer stops rows from pointing at a parent
that is gone, so both sides check for it in code:

- **Writers.** The staff route that saves an override first confirms the block exists in the cache
  and its provider is not deleted, and refuses otherwise. The calendar sync skips any provider
  marked deleted, so a late webhook cannot recreate cache rows for someone who has left the clinic.
- **Readers.** The availability query joins overrides to live blocks of active providers and
  ignores the rest; an override whose block has vanished matches nothing until the calendar shows
  that block again.

A guard test fails if a staff-facing write route touches a sync-owned table, or the calendar sync
writes a staff-owned table.

## Column types

- Money is `NUMERIC`, never float.
- Timestamps are timezone-aware.
- Columns filled by an external API are `TEXT` unless the source contract truly caps the length.

## Text that comes from outside systems

A length that looks generous in sample data is a guess about someone else's system. Suppose
`calendar_events.title` were `VARCHAR(200)` and a provider pasted a whole intake checklist into an
event title: the insert fails, and every later change to that provider's calendar fails with it
until someone widens the column. So when an outside system decides what goes in a column, the
column is `TEXT`. If a length limit matters to the product (a title shown on a narrow schedule
card, say), we choose it ourselves as `CHECK (length(col) <= N)` and the code that writes the row
decides whether to truncate or reject.

# Alternatives Considered

## Auto-create schema from models at startup

- Pros: zero ceremony in early development
- Cons: no history, no review, no safe path for destructive changes, drifts between environments
- Why rejected: every environment must be reproducible from the migration history alone

## Separate database per customer

- Pros: one clinic's data cannot be read by another clinic's query even by mistake; queries need
  no tenant filter
- Cons: every migration must run once per clinic, and each clinic needs its own connections, so
  operations work grows with the number of clinics
- Why rejected: a great many small clinics fit comfortably in one database, and tenant
  isolation is `account_id` on every table plus row-level security

## A time-series database for appointment history

- Pros: native time-series features
- Cons: another system to run and back up
- Why rejected: Postgres with good composite indexes handles the volume; revisit if it does not

# Consequences

**Positive**
- Any environment can be rebuilt from migrations plus raw files
- Agents get a short list of hard rules they can check mechanically
- Calendar resyncs are safe because staff-entered data lives in its own tables

**Negative**
- Destructive changes take two deploys
- Natural-key joins without foreign keys need tests to keep them honest

# Agent Rules

- RULE: NEVER auto-create schema (an ORM's create-all, `synchronize: true`, `db push` against a shared database). All schema changes go through migrations.
- RULE: Create migrations with the migration CLI. Never hand-pick a revision id or infer the parent from filenames.
- RULE: After adding a migration, verify the history still has exactly one latest migration before committing.
- RULE: Every transactional migration sets a `lock_timeout` as its first statement.
- RULE: Drops, renames and new NOT NULL constraints use expand, deploy, contract, or carry `-- DESTRUCTIVE-OK: <specific reason>`. The reason names what is removed and why no running code still needs it; a bare word like "cleanup" does not pass review.
- RULE: Tables holding externally sourced records are keyed by the source's natural key (here `(account_id, external_id)`).
- RULE: Staff-facing write routes MUST NOT write sync-owned tables; the calendar sync MUST NOT write staff-owned tables. No foreign key may point from a staff-owned table into a sync-owned one.
- RULE: Where a reference has no foreign key, both the writer and the reader guard against a deleted parent: writers refuse or skip rows whose parent is gone, and readers join to live parents and ignore orphans.
- RULE: Money columns use `NUMERIC`; timestamps are timezone-aware.
- RULE: A column filled by an external API is `TEXT` unless the source contract explicitly caps it. Prefer `TEXT` plus a `CHECK` over `VARCHAR(N)`.
- RULE: Foreign key columns and every filter combination used by a dashboard query get an index; Postgres does not index foreign keys for you.

# Generated Skills

### /add-database-table

**Workflow:** Add a new table with the right key, ownership, types, indexes and migration.

```yaml
---
name: 021-add-database-table
description: |
  Adds a new database table with a natural key, an ownership decision, a migration and indexes.
  Use when user mentions add table, new table, database table, new model, or schema change.
---
```

**Steps:**
1. Define the model (or schema file) with the natural key `(account_id, external_id)` if it holds externally sourced records.
2. Decide ownership: sync-owned or staff-owned. Never both. Register the table in the ownership guard test.
3. Generate the migration with the migration CLI. Set a `lock_timeout` as the first statement.
4. Use `NUMERIC` for money, timezone-aware timestamps, and `TEXT` for any column an external API fills.
5. Add an index for every foreign key column and every dashboard filter combination.
6. Verify the migration history has exactly one latest migration, then run the tests for the touched area.

**Verification:** the migration history has one latest migration, the ownership guard test lists the new table, and the touched-area tests pass.

(Generation creates one skill folder per declared `### /verb-noun` and adds the ADR number as the prefix: `021-add-database-table` once this ADR is numbered 021 in your repo. A second procedure, such as migration hygiene, would be its own `### /verb-noun` block and its own folder.)
