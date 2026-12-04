---
id: S07
title: Post-Deploy Data Fixups
status: Starter
date: 2026-11-09
tags: [deploy, data-migration, fixup, ci-cd, database]
depends_on: [002]
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Where fixups run in your deploy (between schema migrations and app rollout is the default).
> - The per-fixup time ceiling and where longer jobs go instead.
> - The unit you commit per (per account, per batch, per date range).
> - Whether your schema migration tool already has a data-migration feature you would rather use.

# Context

Schema migrations change table structure. Sooner or later the data also needs fixing: a backfill for a new column, a correction for rows a bug wrote wrong, a re-tag after a definition changed.

Putting that work inside a schema migration is fine when it is tiny. Larger fixes have a different shape:

- They take minutes, not milliseconds, and hold row locks that fight live traffic.
- They can fail partway, and the next attempt should resume, not start over.
- They need progress logging to be debuggable in a real environment.

The usual workaround is "run this script by hand after the deploy". Then one environment never gets it, or someone patches production by typing SQL straight into it, unreviewed and unrecorded. Either way, the environments slowly stop holding the same data.

# Decision Drivers

- Every data change to a shared environment is reviewed code, never a typed-in query
- A fix runs exactly once per environment, automatically, as part of the deploy
- Safe to re-run: a retry or a second deploy does nothing harmful
- A permanent record of what ran, when, and how many rows it changed
- A failed fix stops the rollout, so new code never runs on half-fixed data
- No reliance on a human remembering a manual step

# Decision

Data fixes ship as registered, idempotent fixup modules that the deploy pipeline runs once per environment, after schema migrations and before the new app version takes traffic. A fixup record table tracks each one. This refines core ADR-002's "separate one-shot job after deploy" for small fixes: a fixup still runs outside the schema migration, but before rollout, so new code never reads unfixed rows. Work too long for a fixup still runs as a background job after the deploy.

## Deploy order

```
1. Build and push the image
2. Run schema migrations
3. Run data fixups          <- this ADR
4. Roll out the new app version
5. Confirm the running service reports the new version (S05)
```

Step 3 uses the same image as the app. A failed fixup exits non-zero and blocks step 4, exactly like a failed migration.

## A fixup module

| Part | Rule |
|---|---|
| ID | Unique, immutable, date-prefixed (e.g. `20261109_backfill_booking_status`) |
| Description | One line: what it fixes and why |
| Entry point | One function that takes a database session and returns rows affected |
| Selection | The query that picks rows lives in the module, so the PR reviewer sees exactly what it touches |
| Idempotency | A second run matches nothing (select only rows still in the old state) |
| Commit unit | Commit per account, batch or range, so a partial run resumes where it stopped |
| Undo record | Write a structured log line for each row it changes, giving the row id, the column, and the values before and after. Ids only; never personal data |

## Registry

A single registry file names every fixup in the order they run. A written list is better than picking them up by file name: anyone can read the order, a new fixup shows up as one line in the PR diff, and retiring one needs no renames.

- Once a fixup has shipped, its file stays. If it is no longer wanted, replace its body with `return 0` plus a comment giving the reason, so the module and its record row continue to match.
- New entries go at the bottom. Position in the list is part of the contract, because a later fixup is allowed to depend on the data an earlier one produced.

## The record

Each environment keeps one row per fixup, holding its id, a status of `applied` or `failed`, when it ran, how long it took, how many rows it changed, any error text, and which deploy run executed it. A fixup already marked applied is skipped at almost no cost; a failed one runs again on the next deploy. Record rows are the audit trail and are never deleted.

## Failure and backout

- Halt on the first failure; later fixups do not run.
- There is no "down" step. Back out a bad fixup by shipping a corrective fixup, or by rebuilding the data from its source of truth if your pipeline can.
- A fixup stops at the first error. It is recorded as `applied` only when every statement in it succeeded. If a fixup calls an existing script, that script must let its errors reach the runner instead of catching and counting them.

## Fixups that read an outside source

Some fixups compare local rows with an outside system, for example re-syncing appointments against a clinic's calendar provider. An error, a timeout or a page limit from that system says nothing about what exists there, so absence in such a response is never a reason to remove or mark anything locally. A fixup that removes rows, or marks them removed, also refuses to touch more than a set share of the table (for example 20 percent; pick your own) unless the script carries an explicit override. Past that limit it changes nothing and logs an error.

## Size limits

Keep each fixup under a soft time limit (for example 15 minutes; pick your own), and have the runner log a warning when one runs longer. Bigger work moves to a background job that the fixup only queues, so a large backfill cannot stall the deploy.

# Alternatives Considered

## Data work inside schema migrations
- Pros: one mechanism, already ordered.
- Cons: long transactions and locks; no partial progress; one log line per revision.
- Why rejected: suitable only for small updates that finish almost at once and take no meaningful locks. Leave those in migrations; everything else becomes a fixup.

## Manual scripts run after deploy
- Pros: no pipeline change.
- Cons: forgotten, run in one environment and not another, no record.
- Why rejected: this is the failure mode the ADR exists to remove.

## Ad-hoc SQL against the environment
- Pros: fastest in the moment.
- Cons: unreviewed, unrepeatable, unrecorded, and one typo away from an outage.
- Why rejected: never acceptable for a shared environment.

# Consequences

**Positive:**
- Nobody has to ask whether a backfill was ever run.
- Every environment gets the same fix, in the same order, from the same reviewed code.
- A record of what changed data, when, and by how much.

**Negative:**
- One more stage in the deploy, and that stage can break too.
- Discipline needed to write fixups instead of inline migration updates.
- No automatic backout; corrections are new fixups.

# Agent Rules

- RULE: NEVER change data in a shared environment with ad-hoc SQL or a one-off script. Write a fixup module and let the deploy run it.
- RULE: Every fixup MUST be idempotent: select only rows still in the old state, so a second run changes nothing.
- RULE: Give each fixup a unique, date-prefixed, immutable ID and a one-line description.
- RULE: Add fixups only at the bottom of the registry and leave existing order alone. A shipped fixup is never deleted; to retire one, make its function return 0 and say why in a comment.
- RULE: Commit per account or batch so a failed run resumes without redoing finished work.
- RULE: Log an undo record (ids and old values, no personal data) for every row a fixup changes.
- RULE: A fixup that fails MUST raise, so the deploy halts. A count of failed items is a failure, not a summary.
- RULE: Never remove local rows, or mark them removed, because an outside system answered with an error, a partial page or too little data. A fixup that removes rows, or marks them removed, refuses to touch more than a set share of a table (for example 20 percent) without an explicit override in the script.
- RULE: Back out a bad fixup with a corrective fixup. Never edit or delete fixup record rows.
- RULE: Verify a fixup against local data and in CI tests (including a second-run test that changes nothing). Shared environments receive it only through the deploy pipeline.
- RULE: Work longer than the soft time limit (for example 15 minutes; pick your own) runs as a background job that the fixup only enqueues.

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Fixup location: e.g. `src/db/fixups/` with a `registry.ts` exporting the ordered list.
- Runner: e.g. `node dist/scripts/run-fixups.js` run as a one-off container task in the deploy workflow.
- Deploy wiring: e.g. a GitHub Actions step between the migration step and the service rollout step.
- Record table: e.g. created by your migration tool (Drizzle, Prisma, Knex, Alembic), never by the app at startup.
- Time ceiling: e.g. 15 minutes as a starting point; pick your own. Longer work goes to your job queue.
- Commit unit: e.g. per customer account, or per month of imported data.
