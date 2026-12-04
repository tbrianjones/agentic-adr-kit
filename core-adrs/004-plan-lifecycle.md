---
id: 004
title: Plan Lifecycle
status: Accepted
date: 2026-11-09
tags: [planning, feature-plan, ideation, landing, deploy-safety]
impact: high
supersedes: []
depends_on: [001, 002]
---

# Context

An AI agent will build whatever the plan says, and only that. A plan that forgets tests gets no tests. A plan that never names the ADRs gets code that contradicts them. A plan that does not say "review, then document, then land" gets an agent that declares victory after the code compiles.

Without a fixed lifecycle and a fixed plan shape, the wrap-up work (tests, ADR updates, review, documentation) depends on the human remembering to ask for it. Putting that work *into the plan* is what makes the executing agent do it unprompted. Putting a verification gate (`/land`) *after* the work is what makes skipped steps visible.

# Decision Drivers

- The plan is the contract: what is in it gets built, nothing more, nothing less
- Wrap-up work must be in the plan, not in the human's memory
- ADR conflicts must surface before code is written, not in review
- Breaking schema changes must be classified before the first migration exists
- Decisions must be captured where the next agent will find them
- Feature flags are the human's decision; the default is no flag
- Committing must have one point of control that checks the work happened

# Decision

## The lifecycle

```
/plan-ideate -> /plan-harden -> build -> /adr-audit + /review-team -> /plan-capture -> /land
 (Socratic,     (patch missing   (agent    (ADR compliance,            (update the plan  (verify, commit,
  then plan,     guardrails)      executes)  parallel reviewers +       with what was     push, PR into the
  saved on                                   contrarian, fix Act Now)   built, archive)   integration branch)
  approval)
```

| Stage | Skill | Who runs it | Output |
|---|---|---|---|
| Ideate | `/plan-ideate` | The human. It starts almost everything | A development plan with every required section, saved to `docs/developer/{slug}/active/` on approval |
| Harden | `/plan-harden` | The agent, automatically, on every approved plan before any code is written, including plans from `/plan-ideate`. The human may also call it ("harden it") on any plan: plan mode, a debugging session, a pasted spec | Missing guardrail sections patched in; implementation untouched |
| Build | (the plan) | The agent, after the human approves the plan | Code, tests, ADR edits |
| ADR audit | `/adr-audit` | The agent, from the Post-Development Checklist. The human may also call it | Compliance findings on the changed files |
| Review | `/review-team` | The agent, from the Post-Development Checklist. The human may also call it | Findings sorted Act Now / Plan For Later; Act Now fixed in place |
| ADR writing | `/adr-create`, `/adr-update` | The agent, for every row of "ADRs to Update or Create". The human may also call them | New or edited ADR files on the same branch |
| Capture | `/plan-capture` | The agent, from the Post-Development Checklist. The human may also call it after ideation | The same plan document, updated with what was built and moved to `archived/` |
| Land | `/land` | The agent, as the last step of the Post-Development Checklist. The human may also call it | Verified commit with a `Plan:` line, pushed, PR open into the integration branch |

In practice the human starts almost everything with `/plan-ideate` and approves the plan. The agent runs every other stage itself at the right moment. The human can run any stage by name. Documentation regeneration (`/docs-generate`) is not part of the lifecycle: the human runs it periodically, and the agent only suggests it (core ADR-001).

## ADRs come out of every cycle

Writing and updating ADRs is the most important output of the lifecycle. The human may suggest an ADR at any time, but once a repo has more than a few dozen, nobody remembers which ones exist, so the agent owns the job:

- During `/plan-ideate`, the agent reads `docs/adr/REGISTRY.md` (rows: # | Folder | Title | Status), opens the ADR files whose titles match the feature's areas, and proposes either an update to an existing ADR or a new one. It records the result in the plan's "ADRs to Update or Create" section.
- It proposes a new ADR only for a real decision: a technology choice, a boundary, a constraint, a trade-off, or a pattern others must follow. Routine work (a bug fix, a new field, a copy change) gets no ADR.
- The ADR is written in the same branch as the code, from the conversation where the decision was made. That conversation holds the reasons. An ADR reverse-engineered from code later records what was built but loses why.
- In a repo that already has a lot of code, backfill a core set of ADRs from the code, mark the reasons you could not recover as unknown, and let each new feature conversation fill them in.

Small changes (a bug fix, a copy change, one file) do not need the full lifecycle. The trigger is core ADR-002's "non-trivial work" rule: more than 3 files, a new feature, or a refactor.

## /plan-ideate: what it must do

1. **Load context first.** Relevant ADRs (via `docs/adr/REGISTRY.md`, then the ADR files themselves), the `## Chosen Tools` tables in root and local `AGENTS.md`, applicable skills, related plans in `docs/developer/*/active/` and `archived/`, and the current branch state.
2. **Resolve the developer slug** per core ADR-001: read the Developer Identity table in root `AGENTS.md` and match `git config user.name`. With no table, no match, or an empty name, ask the human and offer to add the row. Never guess silently, and never hard-code one developer's slug.
3. **Confirm where the work happens** (new branch name, or current branch). Creating or switching branches needs the human's yes; the plan records the branch name.
4. **Socratic ideation:** problem space before solution space. Who has this pain? What does success look like? What are we explicitly NOT building? Challenge constructively ("is this v1?", "this overlaps with X, extend it instead?"). Absorb pasted research and reflect it back. Do not invent decisions; capture what the human decides.
5. **Probe for the commonly missed items:** tests needed, ADR implications, existing code to reuse, edge cases (empty data, missing permissions, wrong account), data architecture (see Required Patterns), logging and PII.
6. **Propose ADR work.** From the registry and the ADR files, propose updates or new ADRs for the real decisions made in the conversation, get the human's yes, and record them in "ADRs to Update or Create".
7. **Conflict and duplication sweep (required).** Walk the proposal against each relevant ADR and against the Chosen Tools tables. For each contradiction or duplicate tool, present it explicitly and offer three choices: proceed with override, change approach to comply, or pause. Every consented override goes into `## Deliberate ADR Overrides` (the process is core ADR-001, "Overriding an ADR"). If none, say so out loud: "Conflict sweep: clean." Never skip silently.
8. **Deploy safety sweep (required).** Classify every schema change Safe / Breaking / Data Migration (core ADR-002). Breaking changes get a Deploy Boundary.
9. **Architecture risk assessment.** If the feature touches database schema, the public API surface, a third-party integration, AI inference, infrastructure, or cross-cutting code (auth, middleware, shared utilities), recommend an engineering review and produce a copy-pasteable review request for your team's channel. Record the status in the optional Engineering Review section: Requested, Skipped, or Not needed.
10. **Signal readiness** when the problem is clear, the scope bounded, and the key decisions made. Then write the plan from `docs/templates/plan.md`.
11. **Save on approval.** When the human approves the plan, save it to `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md`. That file is the plan of record for every later stage.

## Required plan sections

**The canonical spec is `templates/plan.md` in this kit, installed in your repo at `docs/templates/plan.md`.** This table lists the same sections, by the same names, in the same order. `/plan-ideate` writes from it, `/plan-harden` audits against it, `/plan-capture` updates it, and `/land` checks it. If this table and the template ever disagree, the template wins; fix this table.

Required sections (1-14) are always present. A required section that does not apply says so in one line; it is never omitted. Optional sections keep the position shown, or are left out.

| # | Section | What it holds |
|---|---|---|
| 1 | **Summary** | 2-3 sentences: what we are building and why. Includes the branch |
| 2 | **Complexity Assessment** | Areas touched (backend, database, frontend, pipeline, infrastructure, integrations) and a level: Low (1-2 areas), Medium (3), High (4-5), Very High (6+, consider splitting) |
| opt | Engineering Review (optional) | Risk categories triggered, status Requested / Skipped / Not needed, and the review request |
| 3 | **Relevant ADRs** | Table: ADR, what it governs, key rules for this feature. The executing agent reads these before writing code |
| 4 | **Deliberate ADR Overrides** | Table: ADR or Chosen Tool, rule overridden, reason, ADR file to update. **Never omitted.** If empty, exactly: `None. Feature complies with all relevant ADRs and Chosen Tools.` |
| opt | Relevant Skills (optional) | Skills to use during development |
| 5 | **Scope** | In scope, and Out of scope (do not build). Out of scope is what stops an agent from over-building |
| opt | Feature Flags Introduced (optional) | Only when the human decided to add a flag |
| 6 | **Implementation Phases** | Phase 1..N, each a concrete list of changes. Mark the Deploy Boundary between phases if there is one |
| 7 | **Required Patterns** | Only the areas this feature touches, copied from the stack profile below, plus feature-specific patterns |
| 8 | **Deploy Safety Classification** | Table: migration, category (Safe / Breaking / Data Migration), deploy phase. Deploy Boundary, or "N/A, single deploy" |
| 9 | **Tests to Write** | Table: test, file, what it validates, related ADR. Derived from the phases (new route = auth boundary test, new table = isolation test, new calculation = known-answer test) |
| 10 | **Logging** | Table: event, level, structured fields. PII handling ("No PII in this data flow" if true). New alerts, or "none" |
| 11 | **ADRs to Update or Create** | Table: ADR, change needed, why. Includes every override row |
| 12 | **Post-Development Checklist** | The fixed checklist below, word for word |
| opt | Live Verification (optional) | 2-4 named checks a human (or CI) runs after deploy |
| 13 | **Landing Criteria** | Checkboxes `/land` verifies |
| 14 | **Agent Quick Start** | Files to load, ADRs to read, skills to use, areas to explore: enough for a fresh agent to execute without a human |
| opt | As Built (optional until capture) | Written by `/plan-capture`: what was built, decisions, deviations, ADR changes, Plan For Later items, Landing Criteria results. Required in an archived plan |

### The Post-Development Checklist (verbatim in every plan)

The executing agent MUST complete ALL of these after implementation, in order:

1. **Write tests** listed in Tests to Write. Verify they pass.
2. **Create or update ADRs** listed in ADRs to Update or Create (`/adr-create`, `/adr-update`), including every Deliberate ADR Overrides row.
3. **Audit ADR compliance.** Run `/adr-audit` on the changed files.
4. **Review.** Run `/review-team` and fix every Act Now finding. Record Plan For Later items in this plan.
5. **Run tests** for every touched area per the repo's test-execution model (core ADR-002). CI runs the full suite.
6. **Fix test failures** and re-run until green.
7. **Capture.** Run `/plan-capture` to update this plan with what was built and move it to `docs/developer/{slug}/archived/`.
8. **Land.** Run `/land` to verify, commit, push, and open the PR into the integration branch. Make no commits before this step.

### Landing Criteria (default set)

- [ ] Every test in Tests to Write exists and passes
- [ ] Every row in ADRs to Update or Create has a matching ADR file change on this branch (or a recorded reason)
- [ ] Every Deliberate ADR Overrides row has a matching edit to the named ADR file on this branch
- [ ] `/adr-audit` and `/review-team` ran; no Act Now or critical findings remain
- [ ] Tests for touched areas were run and pass
- [ ] This plan was updated by `/plan-capture` and lives in `docs/developer/{slug}/archived/`

### Stack profile (fill in for your stack): Required Patterns

<!-- STACK PROFILE: replace these examples with your own. This is the ONLY copy: /plan-ideate and /plan-harden copy the relevant subsections from here into each plan. Each bullet should cite the ADR that owns it. -->

**Database (if the feature touches the database)**
- Schema changes go through your migration tool (Drizzle, Prisma, Knex, Flyway, ...). Never auto-create or auto-sync schema at app startup
- Every query binds request-derived values as parameters. Never interpolate or concatenate into SQL text
- If you store data for more than one account, every table carries its owner key (for example `account_id`) and every query filters by it
- Use natural keys where they exist (for example `account_id` + `external_id`)
- **Keep pipeline data and user data in separate tables.** Tables loaded from an external data source can be truncated and rebuilt from the raw files at any time. A user-entered field (a note, a category, a manual override) stored in one of those tables is lost on the next rebuild. User data lives in its own table, linked to pipeline data by natural key. A mixed table is a red flag in ideation and a warning at `/land`

**API routes (if the feature adds or changes routes)**
- Every non-public route sits behind your auth middleware; identity and owner come from the verified session or token, never from the request body or query string
- New routes are added to your auth boundary test list
- Validate input at the boundary (for example zod schemas in a Node/TypeScript backend); return consistent error shapes

**Frontend (if the feature adds or changes UI)**
- Use the project's API client hook, never raw `fetch` in components
- Wait for auth or session readiness before fetching data-dependent content
- Use the Chosen Tools for styling, icons, and charts; no second library in a category
- In Next.js App Router, mark components that use hooks, state, or browser APIs with `"use client"`
- Handle loading, empty, and error states

**Data pipeline (if the feature touches ingestion)**
- Store the raw source file (for example in object storage, partitioned by day) before transforming it. Raw storage is the audit trail and the rebuild source
- Deduplicate by content hash; transforms are idempotent and re-runnable
- Validate each transformed row and count rejects with a reason; never drop rows silently
- Respect API rate limits with backoff; track sync state per source and time window

**Infrastructure (if the feature touches cloud, containers, or CI)**
- Local development runs in Docker; no app code or dependencies installed on the host
- Cloud resources are defined as code (IaC, for example Terraform, Pulumi or AWS CDK). No manual console changes
- New secrets are declared in your secrets manifest or store before the code that reads them. Never commit secrets
- Deploys go through CI (for example GitHub Actions), not from a laptop

**Logging (every feature with backend changes)**
- Structured logging only; never raw console output (`console.log` and the like) in committed code; never log customer PII (names, addresses, emails, phone numbers)
- Carry a correlation or request id on every log line
- Log business events at INFO, failure conditions at ERROR, with stable event names

## /plan-harden

Finds the plan (lookup order below), reads the section list from `docs/templates/plan.md` (falling back to the kit's `templates/plan.md`), checks which sections are present, analyzes the implementation phases for migrations, new routes, new tables, new pages, and new dependencies, then fills in what is missing, including Agent Quick Start and Complexity Assessment.

- **Run by the agent** (the normal case, on every approved plan before code): patch missing sections automatically; ask the human only about rows marked `NEEDS USER DECISION` (a possible ADR conflict, a flag decision)
- **Run by the human:** show the hardening report first, then patch
- Additive only: never rewrite a section that exists, even partially
- Never touch the implementation phases
- One pass, one file edit
- Ends by pointing to development: "Start development; the Post-Development Checklist handles the rest."

## Finding the plan

Every skill that needs the plan looks in this order and says which file it used:

1. `docs/developer/{slug}/active/` (newest file matching the branch or topic), then `docs/developer/*/active/` and `docs/developer/{slug}/archived/` for a plan already captured
2. `.claude/plans/`, then `~/.claude/plans/` (Claude Code's plan-mode default). `~/.claude/plans/` is shared by every project on the machine, so a file found there is used only after the agent shows its path and first heading and the human says yes, and it is never copied into the repo without that yes

If no plan is found, the skill says so loudly. `/land` treats a missing plan as a hard failure for the override and ADR-update checks rather than skipping them silently.

## /plan-capture

Updates the plan of record; it does not write a second document.

| Context | Detected by | Result |
|---|---|---|
| Post-development (built) | Code edits, test runs, review output in the session | The plan in `active/` is updated with what was built (As Built section; phase status; decisions; deviations; ADR changes; Plan For Later items; Landing Criteria results) and moved to `docs/developer/{slug}/archived/` (or a matching existing `YYYYMM-topic/` subfolder) |
| Post-ideation (not built yet) | No implementation evidence in the session | The plan is saved or refreshed in `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md` and stays there |

The captured plan keeps the template's sections and order. Deliberate ADR Overrides is never dropped (with no overrides it reads exactly `None. Feature complies with all relevant ADRs and Chosen Tools.`), and Landing Criteria is kept with its results.

Rules of capture: product first, technical second; only capture what was decided, never invent; ask about gaps by category instead of leaving empty sections; verify every file path mentioned. It ends by printing the line for the commit message: `Plan: docs/developer/{slug}/archived/[{subfolder}/]{file}.md`.

## Active to archived

| State | Location | Trust |
|---|---|---|
| Planned, not yet built | `docs/developer/{slug}/active/` | Current, may drift; verify against code |
| Built and landed | `docs/developer/{slug}/archived/` (optionally `YYYYMM-topic/`) | Historical record; never current guidance |

`/plan-capture` moves the plan from `active/` to `archived/` at the end of development. A new archive subfolder name is proposed to the human before creation. Agents never follow an archived plan as instructions.

## /land

`/land` is the commit step. The executing agent makes no ad-hoc commits before it, and runs it as the last step of the Post-Development Checklist. It checks that the work happened; it does not redo it.

| # | Check | Result if missing |
|---|---|---|
| 1 | Fast gates (lint, type check, migration sanity) | Block |
| 2 | Tests were run and pass; every planned test file exists | Block on failures; offer to write missing tests |
| 3 | Plan found and captured into `archived/` | Warn; offer `/plan-capture`. No plan at all: hard fail for Checks 5 and 6 |
| 4 | Quick ADR compliance spot-check of changed files | Block on critical violations |
| 5 | Every Deliberate ADR Overrides row has its ADR file in the branch diff | **Hard block**. Plan has no Deliberate ADR Overrides section at all: warn; suggest `/plan-harden` |
| 6 | Every ADRs to Update or Create row has a matching ADR file change in the diff, or a recorded reason | **Hard block** |
| 7 | Feature flags: the diff adds a flag the plan's Feature Flags Introduced section does not list | Warn (advisory, never blocks) |
| 8 | Deploy safety: auto-classify every new migration (drop, rename, type change, NOT NULL on existing column, data-mutating SQL = red); compare with the plan's Deploy Safety Classification | **Hard block on red** unless explicitly overridden after engineering review; warn on disagreement with the plan |
| 9 | Architecture review happened | Warn; offer a quick review |
| 10 | Plan's Landing Criteria | Report unmet criteria |
| 11 | Unrelated uncommitted files | Ask: commit all, feature files only, or handle separately |

The "diff" in every check is the working tree against the base: `git diff --name-only origin/{base}` (committed and uncommitted tracked changes) plus untracked files from `git status --porcelain`. Nothing is committed before `/land`, so a commit-range diff would see nothing.

Then it commits on the feature branch with a structured message:

```
{feat|fix|refactor|docs|test|chore}: {summary}

{2-4 sentences: what changed and why}

Plan: docs/developer/{slug}/archived/[{subfolder}/]{file}.md
ADR-Overrides: {ADR ids, only when the plan declares overrides}

Co-Authored-By: {agent} <...>   (if your repo's attribution policy uses one)
```

By default it then prints the pre-push gate line (core ADR-002), pushes, and opens a PR into the integration branch (for example `develop` or `staging`). `--no-pr` stops after the commit. It never targets or merges into the production branch, and agents never open a PR into it: if the repo has no integration branch, `/land` stops after pushing the feature branch (no PR, as with `--no-pr`) and tells the human to open the PR. A human merges PRs into the integration branch; agents push feature branches and open PRs (core ADR-002).

## Feature flags

Default is no flag; add one only when the human decides. A flag the human approves is listed in the optional Feature Flags Introduced section. Root `AGENTS.md` carries the one-line policy in its "Feature Flags" section.

# Alternatives Considered

## Ad-hoc plans, human remembers the wrap-up
- Pros: no template
- Cons: tests, ADR updates, and docs get skipped whenever the human forgets
- Why rejected: wrap-up work that lives in memory gets skipped; the checklist puts it in the plan

## Executing agent commits as it goes
- Pros: fewer steps
- Cons: no single point that verifies the work; skipped steps are invisible
- Why rejected: `/land` as the only commit step makes gaps visible before they reach history

## A second "feature plan" document written after the build
- Pros: a clean narrative of what shipped
- Cons: two documents for one feature drift apart; agents read the wrong one
- Why rejected: one plan of record, updated by `/plan-capture` and archived, keeps the overrides and Landing Criteria next to what was built

## Separate ticket system as the plan of record
- Pros: familiar to teams
- Cons: agents cannot read it reliably; decisions drift away from the code
- Why rejected: plans live in the repo, next to the ADRs they cite

# Consequences

**Positive:**
- The executing agent reviews, tests, documents, and lands without being told
- ADR conflicts surface before code exists, with an explicit human decision recorded
- Every commit traces back to a plan; every plan names its ADRs
- Breaking schema changes are known before the first migration is written
- A fresh agent can resume a plan from its Agent Quick Start

**Negative:**
- Planning takes real time on every non-trivial feature
- Plans are long; humans skim them
- The template must evolve with the stack profile

# Agent Rules

- RULE: Non-trivial work follows the lifecycle: `/plan-ideate`, `/plan-harden`, build, `/adr-audit` and `/review-team`, `/plan-capture`, `/land`
- RULE: Before writing any code for a plan, the agent runs `/plan-harden` on it, even a plan that came from `/plan-ideate`. The human does not have to ask
- RULE: Every planned feature states which ADRs it updates or creates. The agent proposes them from `docs/adr/REGISTRY.md` and the ADR files; the human approves. Propose a new ADR only for a real architectural decision, never for routine work
- RULE: Write or update the ADR in the same branch as the code, while the conversation that made the decision is still in context
- RULE: `docs/templates/plan.md` is the canonical list of plan sections. Every development plan MUST contain its 14 required sections, by those names, in that order. A required section that does not apply says so in one line; it is never omitted
- RULE: The Deliberate ADR Overrides section is NEVER omitted. With no overrides it reads exactly "None. Feature complies with all relevant ADRs and Chosen Tools."
- RULE: When the human approves a plan, save it to `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md`. That file is the plan of record
- RULE: Skills that need the plan look in `docs/developer/{slug}/active/` first, then `docs/developer/*/active/` and `docs/developer/{slug}/archived/`, then `.claude/plans/` and `~/.claude/plans/`, name the file they used, and say so loudly when none is found. A file from `~/.claude/plans/` (shared by every project on the machine) is used only after the agent shows its path and first heading and the human says yes, and is never copied into the repo without that yes
- RULE: Resolve the developer slug per core ADR-001 (Developer Identity table, else ask). Never guess silently
- RULE: The conflict sweep and the deploy safety sweep MUST run during ideation, and the result MUST be stated out loud even when clean
- RULE: Every plan MUST include the Post-Development Checklist word for word, and its last step is `/land`
- RULE: The executing agent makes no ad-hoc commits. `/land` is the commit step, run as the last checklist step
- RULE: `/plan-harden` is additive. It never rewrites an existing section and never touches implementation phases
- RULE: `/plan-capture` updates the same plan document with what was built and moves it to `docs/developer/{slug}/archived/`, keeping Deliberate ADR Overrides and Landing Criteria. Post-ideation capture leaves it in `active/`
- RULE: `/plan-capture` captures only what was decided. Never invent decisions; ask about gaps
- RULE: When a feature lands, its plan lives in `archived/`. Never follow an archived plan as current guidance
- RULE: Every commit for planned work includes a `Plan:` line with the plan path, and an `ADR-Overrides:` trailer when the plan declares overrides
- RULE: `/land` hard-blocks when a declared override or an "ADRs to Update or Create" row has no matching ADR file change, when no plan can be found for those checks, and when a migration is classified red without an explicit override
- RULE: `/land` opens its PR into the integration branch by default and never targets or merges into the production branch. A human merges the PR
- RULE: Keep pipeline data (rebuildable from raw files) and user-entered data in separate tables. Flag any mix in ideation and at `/land`
- RULE: Default is no feature flag; add one only when the human decides

# Generated Skills

None. This ADR declares no generated skills. The kit ships these hand-authored skills that implement it:

| Skill | Purpose |
|---|---|
| `/plan-ideate` | Context load, Socratic ideation, ADR proposals, conflict and deploy safety sweeps, then a plan from `docs/templates/plan.md`, saved to `active/` on approval |
| `/plan-harden` | Audit a plan against `docs/templates/plan.md` and patch in what is missing |
| `/plan-capture` | Update the plan with what was built, move it to `archived/`, print the `Plan:` line |
| `/land` | Verify, commit with the `Plan:` line, push, open the PR into the integration branch (shared with core ADR-002) |
