---
id: S08
title: Field-Level Change Log
status: Starter
date: 2026-11-09
tags: [database, history, audit, change-log]
depends_on: []
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Which entities and fields are tracked first (start with one or two).
> - The `source` values your writers use.
> - Whether you need an account or tenant column, and how it is scoped like your other tables.
> - Retention: keep forever, or prune after a window.

# Context

Most tables hold only the current value. When a value changes, the old one is gone. That hurts in two common cases:

1. **A person edits something and later asks "what was it before, and who changed it?"** Without history, nobody can answer, and a wrong edit cannot be undone with confidence.
2. **An outside source overwrites a value.** Syncing with the calendar provider or the payment processor should mirror what they send, but when they send something wrong, the earlier correct value disappears with it. For example, suppose a clinic asks who changed an appointment's fee and when, and nobody can say whether a staff member or a payment update did it, or what the fee was before.

The two obvious fixes both age badly. A wide history table needs a migration for every new field. A JSON blob of the whole row is hard to query and easy to bloat.

# Decision Drivers

- Answer who, what, when, old value and new value for any tracked field
- Add a new tracked field with no schema change
- Rows stay typed and queryable (filter by entity, field, person, time)
- Writers are idempotent: retries and overlapping writers do not duplicate
- Capture can never lose a change because of ordering or a separate transaction
- Personal data and secrets never land in the log

# Decision

Add one narrow, append-only change-log table with one row per change of one field. The field name is a column, so tracking a new field is a new value, not a new column.

## Table shape (illustrative names)

```
field_change_log
  id            primary key
  entity_type   text      -- e.g. 'provider', 'appointment_type'
  entity_id     text      -- the row that changed
  field_name    text      -- e.g. 'display_name', 'price'
  old_value     text      -- null when the field was first set
  new_value     text      -- null when the field was cleared
  changed_by    text      -- user id, or a system actor like 'import:calendar'
  source        text      -- e.g. 'user_edit', 'import', 'backfill', 'fixup'
  source_ref    text      -- the upstream observation, e.g. raw file hash + row; null for user edits
  changed_at    timestamptz
  created_at    timestamptz default now()
```

Index `(entity_type, entity_id, field_name, changed_at)` for "history of this field" and `(changed_by, changed_at)` for "what did this person change".

## Writers

| Writer | When | Rule |
|---|---|---|
| App edit path | A user saves a change | In the same transaction as the update; read the current value first, write a row only if it differs |
| Webhook or API sync | A calendar change notification, a payment event or an API response overwrites a row | Compare the incoming value with the stored one before overwriting, in the same transaction; `source = 'import'` and `changed_by` is a system actor |
| Backfill | Recovering history for a field that just started being tracked | Walks the stored webhook payloads and the daily payout and dispute files, oldest first; `source = 'backfill'` |

Route every edit of a tracked field through one service function that writes the change row, so no code path can update the field without logging it.

## Deduplication for upstream-observed values

When two writers can record the same upstream change at different times (live import and a backfill from raw files), they will stamp different timestamps for the same observation. Key the dedup on the observation itself, recorded in `source_ref`: the raw file's content hash plus the row position in it (`'sha256:9f2c41e0:row:412'`), or the upstream change id or timestamp when the source supplies one. The live import writes the raw file before it transforms it, so it and a later backfill of that file derive the same `source_ref`. Scope the key to upstream sources only, so user edits are never deduplicated (a user who changes a price from 80 to 95 and back to 80 gets two rows, one per change):

```sql
ALTER TABLE field_change_log
  ADD CONSTRAINT field_change_log_upstream_ref
  CHECK (source NOT IN ('import', 'backfill') OR source_ref IS NOT NULL);

CREATE UNIQUE INDEX field_change_log_upstream_dedup
  ON field_change_log (entity_type, entity_id, field_name, source_ref)
  WHERE source IN ('import', 'backfill');
```

Upstream writers insert only when the observed value differs from the latest logged value for that field as of the observation's time, and use `ON CONFLICT DO NOTHING` against the dedup index:

```sql
INSERT INTO field_change_log
  (entity_type, entity_id, field_name, old_value, new_value,
   changed_by, source, source_ref, changed_at)
SELECT $1::text, $2::text, $3::text, prev.new_value, $4::text,
       $5::text, $6::text, $7::text, $8::timestamptz
FROM (SELECT 1) AS one
LEFT JOIN LATERAL (
  SELECT l.new_value
  FROM field_change_log AS l
  WHERE l.entity_type = $1::text
    AND l.entity_id   = $2::text
    AND l.field_name  = $3::text
    AND l.changed_at <= $8::timestamptz
  ORDER BY l.changed_at DESC, l.id DESC
  LIMIT 1
) AS prev ON true
WHERE prev.new_value IS DISTINCT FROM $4::text
ON CONFLICT (entity_type, entity_id, field_name, source_ref)
  WHERE source IN ('import', 'backfill')
  DO NOTHING;
```

Replaying the same raw file twice inserts nothing new: every row's `source_ref` already exists. A different observation that repeats the current value inserts nothing either, because the value did not change. A genuine return to an earlier value (A, then B, then A again) is a new observation whose value differs from the latest logged one, so it is recorded. `IS DISTINCT FROM` treats a cleared value (null) like any other value. The user-edit path does not use this statement; it writes its row in the same transaction as the update, as in the Writers table.

## What stays out

- Fields holding patient personal data (names, contact details, appointment notes) or secrets are either not tracked, or tracked with a redacted marker (`'[changed]'`) instead of the values.
- Settings a person picks for themselves (for example, which name a provider wants shown on reminders) belong in a settings table of their own. The log is a record of the past, never the home of current values.

# Alternatives Considered

## Wide history table (one column per tracked field)
- Pros: one row per snapshot, easy to read.
- Cons: a migration for every new field; mostly-null rows.
- Why rejected: does not scale with the number of fields.

## JSON snapshot of the whole row
- Pros: no schema change, captures everything.
- Cons: hard to query by field; stores unchanged data; easy to capture personal data by accident.
- Why rejected: queryability and data minimization matter more.

## Database triggers
- Pros: no app code path can skip them.
- Cons: hard to know `changed_by`; logic hidden from the app; harder to test and to exclude sensitive fields.
- Why rejected for the default. A team that wants hard enforcement can add triggers later, using the same table shape.

# Consequences

**Positive:**
- "Who changed this, and from what?" has an answer.
- Wrong edits and bad upstream overwrites can be restored from a known prior value.
- New fields opt in with no migration.

**Negative:**
- Every tracked write does an extra read and insert.
- The table gets bigger as values change, by one small row for each real change rather than for each save; add a pruning job if its size becomes a concern.
- Values are stored as text; readers convert back to the field's type.

# Agent Rules

- RULE: Write a change-log row in the SAME transaction as the update it describes, reading the old value before the overwrite.
- RULE: Write a row only when the value actually changed. A save with no change writes nothing.
- RULE: Update tracked fields only through the service function that writes the change log. Never bypass it with a direct update.
- RULE: Track a new field by adding a new `field_name` value and its capture call. Never add history columns or switch to a JSON blob.
- RULE: Never store patient personal data or secrets in `old_value` or `new_value`. Exclude the field or write a redacted marker.
- RULE: Treat the change log as append-only. Never update or delete rows except through a documented retention job.
- RULE: Import and backfill rows MUST carry a `source_ref` naming the upstream observation (raw file hash plus row, or upstream change id), dedup on it with a unique index limited to upstream sources, and insert only when the value differs from the latest logged value for that field. Never dedup on the value alone, and never dedup user edits.
- RULE: Keep current user choices in their own table; the change log is history, not state.
- RULE: Every row MUST have `changed_by` and `source`. Use a named system actor for imports and jobs, never null.

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Database: e.g. Postgres; table created by your migration tool (Drizzle, Prisma, Knex, Alembic).
- Service seam: e.g. `updateFields(entityId, changes, actor)` in one service module per entity.
- First tracked fields: e.g. the fields users edit most and the fields an import overwrites.
- Upstream writer: e.g. the webhook handler and the API sync compare incoming values with stored ones before overwriting.
- Backfill source: e.g. stored webhook payloads (calendar change notifications, payment events) plus the payment processor's daily payout and dispute files, all saved to object storage before transform and walked oldest first.
- Readers: e.g. a "History" panel on the record's page and a "restore previous value" action.
