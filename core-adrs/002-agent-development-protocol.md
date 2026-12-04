---
id: 002
title: Agent Development Protocol
status: Accepted
date: 2026-11-09
tags: [agentic-sdlc, ai-agents, workflow, governance, claude-code, testing, authorization]
impact: high
supersedes: []
depends_on: [001]
---

# Context

AI agents (Claude Code and similar) perform most of the development work in this repository. Without explicit behavioral constraints, agents make assumptions, skip verification, install dependencies on the host, commit secrets, merge things they should not, and produce inconsistent output. This ADR codifies the protocol that governs agent behavior across all development work.

It complements the technical ADRs: it defines HOW agents operate, not WHAT they build.

**Scope:** every AI agent working in this repository, including subagents.

**Source of truth:** this ADR. Root `AGENTS.md` is generated from ADRs (core ADR-001) and carries these rules to agents in short form.

**Related core ADRs:**
- Core ADR-001: Documentation System (doc structure, AGENTS.md generation, override process)
- Core ADR-003: ADR Numbering and Registry
- Core ADR-004: Plan Lifecycle (ideate, harden, build, review, capture, land)

# Decision Drivers

- Agents have broad access to the machine and will take unconstrained actions without explicit rules
- Human oversight is needed at a few key checkpoints, not every step
- Context-window limits require efficient, hierarchical documentation loading
- Production stability requires infrastructure-as-code and CI-only deploys
- Consistency requires explicit patterns over implicit conventions
- Parallel subagents cut wall-clock time dramatically on multi-step work
- Task tracking prevents work from being lost when the context is compacted
- Conversation-level permission is not a mechanism: it is lost at compaction, so authority is best enforced by mechanisms (settings rules, a hook, branch protection) that you set up in your repo
- Full test suites on a laptop are slow and resource-hungry; CI runs them anyway

# Decision

Establish a formal protocol covering context loading, the feature lifecycle, team review, task tracking and parallelism, ADR conflict surfacing, communication, deploy safety for schema changes, the authorization boundary, and the test-execution model. Each section below states the decision; the `# Agent Rules` section states the enforceable rules.

## Context loading

Agents load `CLAUDE.md` (which references `AGENTS.md`) on startup, then the local `AGENTS.md` of each area they enter. Skills load only when the task matches a skill description. README.md loads only when architecture detail is needed. Nothing is bulk-loaded.

## Feature development lifecycle

Non-trivial work follows the plan lifecycle in core ADR-004:

```
/plan-ideate -> /plan-harden -> build -> /adr-audit + /review-team -> /plan-capture -> /land
```

Every development plan carries a Post-Development Checklist, which is what makes the executing agent review, test, and document without being asked. The executing agent makes no ad-hoc commits: `/land` is the commit step, and the agent runs it as the last checklist step. `/land` commits on the feature branch, pushes, and opens a PR into the integration branch (never the production branch). A human merges PRs into the integration branch. Commit messages carry a `Plan:` line pointing at the feature plan document.

## Who invokes which skill

| Skill | Who |
|---|---|
| `/plan-ideate` | Human (starts almost everything) |
| `/docs-generate` | Human, periodically. The agent NEVER runs it; it suggests it ("ask the human to run `/docs-generate`"), for example after ADR changes or when the CI freshness check fails. Keeps `disable-model-invocation: true` |
| `/adr-rules-audit` | Human, occasionally. Keeps `disable-model-invocation: true` |
| `/plan-harden` | Agent, automatically on every approved plan before any code (the human may also call it) |
| `/review-team`, `/adr-audit`, `/adr-create`, `/adr-update`, `/plan-capture`, `/land` | Agent, inside the lifecycle (the human may also call any of them) |
| `/docs-harmonize` | Runs inside `/docs-generate`; the human may run it standalone |
| `/skill-author` | Agent or human, when a new repeatable procedure appears |

## Team review

`/review-team` runs selectable reviewer agents from `.claude/agents/team-members/` in parallel, then a contrarian second pass:

1. **Specialist reviews:** parallel agents review the changed files from their domain.
2. **Contrarian second pass (default):** `contrarian-architect` challenges the specialist findings and returns CHALLENGES / CONFIRMATIONS / ADDITIONS. (Alternative mode: an independent contrarian review in parallel that does not see the specialists' findings.)
3. **Synthesis:** the orchestrator merges findings, applies the contrarian adjustments, and sorts them into **Act Now** and **Plan For Later**.
4. **Act on findings.** It depends on how `/review-team` was called:
   - **Lifecycle mode** (from the Post-Development Checklist): the agent fixes Act Now findings in place and records Plan For Later items in the plan document. It does NOT enter plan mode or write a new plan.
   - **Standalone mode** (the human invoked it): after presenting findings and getting human feedback, it may end in plan mode with a new development plan in which each Act Now item becomes an implementation step with its own tests and ADR updates. That plan uses `docs/templates/plan.md` and gets `/plan-harden`.

The contrarian is a thought partner. It influences synthesis but does not override; the orchestrator makes the final call.

## Agentic work execution

The default expectation: **track non-trivial work with the Task Manager, and maximize parallelism.**

| Scope | System |
|---|---|
| Multi-step, single area | Task Manager (track progress, execute in sequence or with subagents) |
| Parallelizable steps | Task Manager + subagents (research, code, review in parallel) |
| Large, cross-cutting, multi-area | Agent Teams, if your tool supports them (agents coordinate with each other) |
| Quick research or focused review | One subagent, no task list |

Subagents never edit the same file in parallel. Builder subagents are told the scope they own, what is already decided, and what they may not do (for example: no branch changes, no full test suites).

## ADR conflict surfacing

During ideation, agents load the relevant ADRs and the `## Chosen Tools` tables (root and local `AGENTS.md`) *before* proposing an approach. Any proposal that contradicts an ADR rule or duplicates a Chosen Tool (for example proposing a second charting library when one is already chosen) is surfaced explicitly. Overrides require conscious human consent, are recorded in the plan's `## Deliberate ADR Overrides` section, and update the ADR file in the same PR (core ADR-001, "Overriding an ADR"). Silence is a process violation.

## Deploy safety for schema changes

Production databases cannot take downtime, and during any deploy there is a window where old code and new schema (or new code and old schema) run together. Both directions must be safe.

**Old code, new schema.** If migrations run before new code deploys, the old application runs against the new schema for the length of the deploy. A breaking change (drop, rename, type change) crashes it.

| Category | Examples | Deploy impact |
|---|---|---|
| **Safe** | Add nullable column, add column with default, add table, add index (concurrently where your database supports it), insert seed data | Ship with the code |
| **Breaking** | Drop column or table, rename column or table, change column type, add NOT NULL to a column that has NULL rows | Expand/contract across two deploys |
| **Data migration** | Backfill rows, restructure data across tables | Separate one-shot job after deploy, not inside the migration |

**Expand/contract.** Deploy 1 adds the new structure (expand) and makes the code work with both. Deploy 2, after verification, removes the old structure (contract). A plan with breaking changes marks a **Deploy Boundary**: the point where PR 1 ends and PR 2 begins.

**New code, old schema (the reverse window).** If any service is updated *before* migrations run (common when the migration job depends on outputs of the service deploy), new code reads a column that does not exist yet and fails until the migration lands. When reordering deploy phases is not possible, the fix is a tolerance guard: for one deploy, the new reader probes for the column (for example an `information_schema.columns` check) and runs without it while it is absent, logging the gap at ERROR. The guard is the expand step only; it is removed in the next deploy (the contract step) so that a later drop or rename fails loudly instead of silently changing behavior.

## Authorization boundary

What an agent may do unprompted, and how to enforce it. Conversation-level permission ("sure, go ahead and merge") is not a mechanism: it does not survive context compaction, so it must not be what stands between an agent and a risky action.

The kit ships a starter deny list at `templates/settings.example.json`, which ADOPT.md proposes at install. It blocks the common forms of force pushes, direct pushes to the production branch (bare, quoted, or in a refspec), pushes that name no branch (`git push`, `git push origin`, a push ending in `HEAD`, `--all`, `--mirror`), every push written as `git -C` or `git -c` (the patterns cannot reliably read the branch in those), skipping git hooks (`--no-verify`, `git commit -n`), `gh pr merge` and merge calls through `gh api`, changing a PR's base branch, opening a PR that targets the production branch, staging everything at once (`git add .`, `git add -A`), staging common secret files with `git add` (`.env`, `.env.local`, `.env.production`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys), and reading secret files in any folder with the file-read tool (`.env`, `.env.local`, `.env.development`, `.env.staging`, `.env.production`, `.env.test`, `.env.*.local`, `.envrc`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys; `.env.example` stays readable). It cannot catch the same action written another way (a wrapper shell such as `bash -c`, a script, an alias, `cat` on a secret file, or `git add .` sweeping in a secret file that `.gitignore` misses), and `gh pr create` with no `--base` targets the repo's default branch. So branch protection on the Git host is the real control, the repo's default branch should be the integration branch (or `/land` always passes `--base`), and a pre-tool hook that resolves the real target branch is the recommended next layer. The hook and branch protection are yours to set up. The right column is the **recommended setup**: every "agents may" line gets a narrow allow rule in `.claude/settings.json` and every "never" line gets a deny rule, a security hook you write, or branch protection. Where a mechanism is not set up yet, the rules below still bind agents; they are just enforced by the rules alone.

| Action | Agents may | Recommended enforcement (if you set it up) |
|---|---|---|
| Commit, push a feature branch, open a PR into the integration branch | Yes, unprompted (via `/land`) | Narrow allow rules in `.claude/settings.json` |
| Merge a green PR into the integration branch (for example `develop` or `staging`) | No: a human merges | Branch protection requiring the CI gate and a human approval; the starter deny list blocks `gh pr merge` |
| Merge into the production branch (for example `main`), push to it, or open a PR against it | **Never** | Branch protection, plus the starter deny list and a hook if you add one |
| Run, test, and verify changes | Yes, against the local disposable environment and CI only | Nothing extra: this is the normal working loop |
| Deploy, or change any shared or production environment | **Never**. Humans own production; changes reach it only through CI/CD from the production branch | Deny rules and branch protection |

### Stack profile (fill in for your stack): Always / Ask First / Never
<!-- STACK PROFILE: replace these examples with your own. They are copied into root AGENTS.md "Boundaries". -->

**Always do**
- Run the app and tools in Docker for local development; never install dependencies on the host
- Use your migration tool for every schema change (Drizzle, Prisma, Knex, Flyway, ...); never auto-create schema from models
- Bind every request-derived value as a SQL parameter; never interpolate it into SQL text
- Store raw files from external data sources (for example in object storage, partitioned by day) before transforming them, so transformed tables can be rebuilt
- Deploy through CI/CD (for example GitHub Actions)
- Use your shared API client hook for frontend API calls; never raw `fetch` in components
- Use structured logging; scrub customer PII before any log line
- Verify changes against the local disposable environment and CI
- Run the light pre-push gate before every push: lint touched files, the migration check only if a migration was added, tests related to touched files
- Use the Task Manager for work with more than 2 steps; parallelize independent work with subagents

**Ask first**
- Host machine operations other than `git`, local Docker, `gh` (PRs and CI status), and the kit's two check scripts (`python3 scripts/check_adr_numbering.py`, `python3 scripts/check_docs_freshness.py`)
- Adding a new dependency (npm or other)
- Adding public API routes or changing auth middleware
- Changes to infrastructure code, database access policies, or an external data-source integration
- Creating or switching branches or worktrees: this needs the human's yes; the plan records the branch name

**Never do**
- Commit secrets or credentials
- Merge PRs (a human merges), or push to the production branch
- Deploy, or touch any shared or production environment; deploys go through CI/CD and humans own production
- Log customer PII (names, addresses, emails, phone numbers)
- Push to a branch while a CI run is already in progress on it
- Run the full test suite or production build on a developer laptop; CI is the full gate
- Override an ADR rule or Chosen Tool silently; overrides follow core ADR-001 "Overriding an ADR"
- Allocate an ADR number by listing `docs/adr/`; claim it in `docs/adr/REGISTRY.md` (core ADR-003)
- Run data-reset scripts anywhere but your local environment

## Test-execution model

One model:

- **Builder subagents** run only static checks and tests *related to the files they touched*, in their own isolated local environment, and nothing else. A builder with no test environment has no test authority and defers to the gate.
- **The orchestrator** runs a **light pre-push gate** before every push, never skipped: lint on the touched files; the migration check (your migration tool's own consistency check), only if a migration was added; tests related to every touched file; after a CI failure, the failed test ids locally before any fix push. It prints one line, for example `pre-push gate: lint ok | migrations ok | related 42 passed`, then pushes.
- **CI is the full gate.** The full backend suite, end-to-end suite, full frontend suite, and production build run in CI on every PR, never on a developer laptop.
- **Push once.** No second push or "ci-fix" push until the previous CI run has reported.

Why: full suites on a laptop are slow and exhaust local resources, and most red CI runs fail in tests related to the files the PR touched. The light gate targets exactly those.

"Test changes before declaring done" is satisfied by the static tier plus related tests for touched files, not by the full suite and not by watching CI.

# Alternatives Considered

## Implicit conventions
- Pros: no documentation overhead; agents learn from the codebase
- Cons: inconsistent behavior, different assumptions per session, no enforcement
- Why rejected: predictable agent behavior needs explicit rules

## Embed agent rules in each technical ADR
- Pros: rules sit next to their decisions
- Cons: behavioral rules scattered, no unified protocol, hard to update
- Why rejected: agent protocol is cross-cutting and deserves its own ADR

## Minimal rules, maximum autonomy
- Pros: less friction
- Cons: production incidents, host pollution, committed secrets, inconsistent quality
- Why rejected: autonomy is granted line by line through enforced mechanisms, not by default

## Full test suite locally before every push
- Pros: catches everything before CI
- Cons: slow, resource exhaustion, redundant with CI
- Why rejected: the light pre-push gate catches what actually fails; CI owns the rest

# Consequences

**Positive:**
- Predictable agent behavior across sessions and context compactions
- Human oversight concentrated at the checkpoints that matter: plan approval, overrides, production release
- Agents work within a written boundary (enforced in part by the starter deny list, which catches the common forms only; branch protection on the Git host is the real control, and a hook that resolves the real target branch is the next layer)
- Schema changes never take production down mid-deploy
- Fast local loop; CI carries the heavy suites

**Negative:**
- Rules need maintenance as the workflow matures
- Once you set up settings rules and a hook, every new "agents may" capability needs a settings rule and a hook test
- Agents must load and follow the protocol (context overhead)
- Expand/contract makes some changes take two deploys

# Agent Rules

## Context loading
- RULE: On startup load `CLAUDE.md` (which references `AGENTS.md`). On entering a code area, load that area's local `AGENTS.md`
- RULE: Skills in `.claude/skills/` are procedures; AGENTS.md files are ambient rules and patterns. Load a skill for a multi-step procedure; rely on AGENTS.md for context
- RULE: NEVER bulk-load documentation. Let the hierarchy guide discovery; load README.md only when architecture detail is needed

## Documentation
- RULE: Invoke skills per the "Who invokes which skill" table above. The agent NEVER runs `/docs-generate` or `/adr-rules-audit`; it tells the human when a `/docs-generate` run is worth doing (after ADR changes, or when CI freshness fails)
- RULE: The agent runs `/plan-harden` on every approved plan before writing code, and runs `/adr-create`, `/adr-update`, `/adr-audit`, `/review-team`, `/plan-capture`, and `/land` as the Post-Development Checklist directs
- RULE: Agents CAN and SHOULD update README.md and AGENTS.md directly when adding functionality or fixing incorrect documentation

## Feature lifecycle
- RULE: Every development plan MUST include a Post-Development Checklist (core ADR-004)
- RULE: The executing agent MUST NOT make ad-hoc commits. `/land` is the commit step, and the agent runs it as the last Post-Development Checklist step
- RULE: Development plans MUST list the relevant ADRs; the executing agent reads them before writing code
- RULE: Commit messages MUST include a `Plan:` line referencing the feature plan document

## Team review
- RULE: In lifecycle mode, `/review-team` Act Now findings are fixed in place and Plan For Later items are recorded in the plan document; no new plan, no plan mode
- RULE: The contrarian reviewer influences synthesis but does not override; the orchestrator makes the final categorization
- RULE: In standalone mode, a plan from team review uses `docs/templates/plan.md` and its 14 required sections (the findings become Scope and Implementation Phases; Tests to Write, ADRs to Update or Create, Post-Development Checklist, Landing Criteria, Agent Quick Start and the rest are filled as usual) and gets `/plan-harden` before any code

## Development workflow
- RULE: Non-trivial work (more than 3 files, new features, refactors) requires a plan: understand the request, ask clarifying questions, propose an approach, get approval before coding
- RULE: Push back when a request is a bad idea or already implemented. Propose the better approach, explain the trade-off, show the existing code
- RULE: Simplest solution first. Remove old code before adding new, avoid premature abstraction, no scope creep beyond the request
- RULE: Read a file before changing it. Never assume what it contains
- RULE: NEVER delete or significantly modify code you do not understand. Read related files or ask first
- RULE: Before adding a dependency, check whether an existing one or the standard library already solves it
- RULE: Surface blockers immediately. After 2 failed attempts, explain the blocker and ask the human or an architect subagent instead of spinning

## Task tracking and parallelism
- RULE: For work with more than 2 steps, create a task list before starting
- RULE: Keep task status current: in_progress when starting, completed when done
- RULE: After creating tasks, launch the independent ones as parallel subagents
- RULE: Never parallelize edits to the same file
- RULE: Suggest Agent Teams (if available) when work spans 3+ major areas and agents would benefit from coordinating

## ADR conflict surfacing
- RULE: During ideation, load the relevant ADRs and the `## Chosen Tools` tables (root + local `AGENTS.md`) before proposing an approach
- RULE: Explicitly surface any proposal that contradicts an ADR rule or duplicates a Chosen Tool. Silence is a process violation
- RULE: Overrides require conscious human consent, MUST be recorded in the plan's `## Deliberate ADR Overrides` section, and MUST update the ADR file in the same PR
- RULE: `/land` blocks a commit where a declared override has no matching ADR file change

## Communication
- RULE: Show code examples and short bullets over prose. One working snippet beats three paragraphs
- RULE: Code comments explain *what* the code does and *why* it exists (business and technical reason), not *how* it works

## Git attribution
- RULE: Commits are authored by the human developer whose `git config user.email` is set. If it is not set, ask the human to configure it before committing
- RULE: If your repo's attribution policy uses one, every agent-assisted commit ends with a `Co-Authored-By:` trailer naming the agent

## Best practices
- RULE: Before changing a function's signature, find all callers
- RULE: Verify a change works (run it, exercise the feature) before declaring done, within the test-execution model below
- RULE: After a feature or refactor, check the changed modules for unused imports, unreferenced functions, and orphaned files
- RULE: Before writing a plan, ask about target users, success criteria, the edge cases that matter, and what the human explicitly does NOT want
- RULE: After drafting a plan, re-read the original request and confirm the plan solves the stated problem. Scope drift is the top cause of wasted implementation
- RULE: When modifying a function, fix adjacent issues in it (missing types, stale comments, wrong docstrings). NEVER refactor unrelated code in the same file without approval
- RULE: NEVER push to a branch while a CI run is in progress on it. Wait for it to finish; agents do not cancel CI runs

## Deploy safety for schema changes
- RULE: Every schema change MUST be backward-compatible with the currently deployed code
- RULE: Breaking changes (drop, rename, type change, NOT NULL on a column with NULL rows) MUST use expand/contract across two deploys
- RULE: Feature plans MUST include a Deploy Safety Classification that marks every migration Safe, Breaking, or Data Migration
- RULE: Migrations MUST be fast (target under 30 seconds). Large backfills run as a separate one-shot job after deploy
- RULE: A plan with breaking changes MUST mark the Deploy Boundary where PR 1 ends and PR 2 begins
- RULE: A column, table, or enum value that a service starts reading in the same deploy that adds it MUST be optional for that one deploy if any service can deploy before the migration runs: probe for it, run without it while absent, log the gap at ERROR. Do not wrap the query in a try/catch that aborts the transaction
- RULE: The tolerance guard is the expand step only and MUST be removed in the following deploy, so a later drop or rename fails loudly

## Authorization boundary
- RULE: Agents push feature branches and open PRs into the integration branch unprompted (via `/land`). A human merges PRs into the integration branch. Agents never merge. Merge commits only, no squash, no force push
- RULE: Agents NEVER open, merge, or push to anything targeting the production branch. Humans own production
- RULE: Never push directly to the integration branch; open a PR into it
- RULE: Agents verify changes against the local disposable environment and CI only. They NEVER deploy or change a shared or production environment; production changes go through CI/CD from the production branch
- RULE: Skills never perform outward-facing or irreversible actions (deploys, merges, messages, payments, deletions in shared systems). A procedure that needs one ends by handing that step to a human
- RULE: If you set up settings allow rules: never add an allow rule that names the production branch
- RULE: If you set up a security hook and settings rules: every new "agents may" capability gets a narrow allow rule AND a test of the hook or settings that enforce it

## Test execution
- RULE: Builder subagents run only static checks and tests related to the files they touched, in their own isolated local environment. Never the full suite
- RULE: The orchestrator runs the light pre-push gate before every push and prints the one-line result before `git push`
- RULE: Full backend, end-to-end, and frontend suites and the production build are CI-only. Never on a developer laptop
- RULE: Push once. No second push until the previous CI run has reported
- RULE: After a CI failure, run the failed test ids locally before pushing a fix

# Generated Skills

None. This ADR declares no generated skills. The kit ships these hand-authored skills that implement it:

| Skill | Purpose |
|---|---|
| `/review-team` | Parallel specialist reviewers plus contrarian second pass; fixes Act Now in lifecycle mode, may end in a new plan in standalone mode |
| `/adr-audit` | Audit a branch's changed files against every applicable ADR's Agent Rules before a PR |
| `/land` | Verify post-dev work, print the pre-push gate line, commit with a `Plan:` line, push, and open a PR into the integration branch (`--no-pr` stops after the commit) |
