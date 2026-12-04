---
name: plan-ideate
description: Primes a session for feature ideation using Socratic questioning. Explores the problem space with guided back-and-forth, sweeps the idea against ADRs and Chosen Tools for conflicts, proposes ADR creates and updates, then transitions to plan mode to produce a development plan from docs/templates/plan.md (post-development steps included) and saves it to docs/developer/{slug}/active/ on approval. Use when user mentions ideate, ideation, new feature, feature plan, start planning, brainstorm, plan-ideate, or feature development.
argument-hint: "[feature-topic]"
allowed-tools: Read, Glob, Grep, Write, AskUserQuestion, Agent, Bash(git status *), Bash(git log *), Bash(git diff *), Bash(git branch --show-current), Bash(git branch --list *), Bash(git config user.name), Bash(gh run list *)
---

# Plan: Ideate

Source: core ADR-004 (Plan Lifecycle) and core ADR-001 (Documentation System, "Overriding an ADR").

Prime a Claude Code session for Socratic feature ideation. Guide the user through problem exploration, then produce a development plan (via plan mode) that includes all post-development steps, so the executing agent knows to review, test, fix, document, and land without being told.

This is the first step of the plan lifecycle: `/plan-ideate` -> `/plan-harden` -> build -> `/adr-audit` + `/review-team` -> `/plan-capture` -> `/land`. The human usually runs only this skill. The executing agent runs `/plan-harden` on the approved plan before writing any code (core ADR-004), and runs the later stages from the Post-Development Checklist, ending with `/land`.

## Arguments

- `$ARGUMENTS`: Optional feature topic. If empty, ask the user what they want to build.

---

## Phase A: Context Loading

Run this immediately on invocation, before the conversation starts.

### 1. Identify Topic

Use `$ARGUMENTS` as the feature topic. If missing, ask: "What feature or area do you want to work on?"

### 1b. Detect Developer (for plan output path)

Resolve the developer slug per core ADR-001 (Documentation System):

1. Read the "Developer Identity" table in root `AGENTS.md`.
2. Match `git config user.name` against it. A match gives the slug.
3. No table, no match, or an empty name: ASK the human via `AskUserQuestion` for the slug, and offer to add the row to the table. Never guess silently.

Store the result as `{slug}`. **Every plan path in this skill MUST use `docs/developer/{slug}/...`. Never hard-code a slug.**

### 2. Load Relevant Context

Spawn up to 3 Explore sub-agents in parallel to gather:

**Agent 1: ADRs and Skills**
- Read `docs/adr/REGISTRY.md` (rows: # | Folder | Title | Status) and pick candidate ADRs by title and domain folder. Then read those ADR files: their frontmatter tags, Decision, and `- RULE:` lines say what each one actually governs. The registry does not list rules or tags
- Glob `.claude/skills/*/SKILL.md` and check descriptions for skills relevant to the feature area
- Always note: `/adr-create`, `/adr-update`, `/adr-audit`, `/review-team`, `/plan-capture`, `/land` (used in the Post-Development Checklist)
- Note any domain-specific skills (e.g. an "add a database table" or "add an API route" skill)

**Agent 2: Existing Plans and Code**
- Check `docs/developer/*/active/` for related existing plans
- Check `docs/developer/*/archived/` for past work in the same area (historical context only, never current guidance)
- Explore the codebase areas relevant to the topic: read key files, read each area's `AGENTS.md`, understand current state

**Agent 3: Branch and Repo State**
- Current branch, uncommitted changes, recent commits
- Whether a feature branch for this topic already exists

### 2b. Pre-flight: Base Branch Health (optional, stack-specific)

If your stack has a cheap check for a broken base branch (more than one migration head, lockfile out of sync with the manifest, CI red on the base branch via `gh run list --branch <base> --limit 1`), run it and surface any failure at the TOP of the Phase A summary. Advisory only.

### 3. Present Summary

```
## Context for: {feature topic}

**Relevant ADRs** (source of truth for this area):
- ADR-XXX: {title}: {what it governs}

**Applicable Skills:**
- {skill-name}: {when to use}

**Related Plans:**
- {plan path}: {status} (or "none found")

**Current State:**
- Branch: {current branch}
- {relevant findings about existing code}
```

---

## Phase B: Branch Strategy

Before ideation, confirm where the work should happen. Follow your repo's git workflow (root `AGENTS.md` "Git Workflow" section).

Use `AskUserQuestion` with these options:
- **New feature branch**: suggest a name per your workflow (e.g. `feature/{topic-kebab-case}`)
- **Current branch**: show `{current branch name}`
- **Other**: let user specify

Do NOT create, switch, or delete a branch yourself during ideation. Creating or switching branches needs the human's yes; the plan records the branch name, and the executing agent acts on it. The answer goes into the plan's frontmatter `branch:` and the `**Branch:**` line under `## Summary`.

---

## Phase C: Guided Socratic Ideation

The core of the skill: a natural, guided conversation.

### Reference ADRs as Source of Truth

When exploring how to implement anything, consult the relevant ADRs first. Do not propose approaches that contradict established patterns. Cite specific ADRs when discussing architecture choices. Example: "Per our frontend ADR, all API calls go through the shared client hook."

**Also load the `## Chosen Tools` table from root `AGENTS.md` and the local `AGENTS.md` for each area the feature touches.** These are the authoritative registries for "what we already use for X" and are read directly during the conflict sweep below.

### Conversation Flow

**Start high-level** (problem space before solution space):
- "What problem are we solving? Who experiences this pain?"
- "What does success look like when this is done?"
- "What's the boundary? What are we explicitly NOT building?"

**Go deeper** (as the feature takes shape):
- "What are the user flows involved?"
- "What systems and services does this touch?"
- "What are the performance, security, and compliance constraints?"
- "Which ADRs apply? Do we need new ones?"
- "What tests will we need?" (probe for auth boundary, data isolation, contract tests)

**Challenge constructively**:
- "Is this v1 or can we defer it?"
- "This overlaps with X. Should we extend that instead?"
- "What's the cost of NOT building this?"

**Absorb info dumps.** The user will often paste research, requirements, or competitor analysis. Synthesize, reflect back the key points, and ask clarifying questions. Engage with the content; do not just acknowledge it.

**Use `AskUserQuestion`** at key decision points (approach choices, scope boundaries, priority tradeoffs), but keep the overall flow conversational, not a rigid questionnaire.

### Things to Actively Probe For

These are commonly missed during ideation but critical for the plan:

1. **Tests needed.** Auth boundary tests for new routes? Isolation tests for new tables? Frontend tests for new pages? Contract tests for new integrations?
2. **ADR implications.** Do existing ADRs need updating? Does this feature warrant a new ADR (`/adr-create`)?
3. **Existing code to reuse.** Patterns, utilities, or components to build on.
4. **Edge cases.** Empty data? Wrong owner/account? Missing permissions? Partial failures?
5. **Data architecture.** If the feature stores data, classify each element:
   - **Pipeline data** (populated by an import or sync job, e.g. payout files from a payment processor or calendar sync payloads from a calendar provider API): belongs in pipeline tables that can be truncated and rebuilt from the stored raw files.
   - **User-generated data** (entered or configured by a person in the UI): belongs in user-data tables (settings, notes, manual overrides).
   - **Mixed (user + pipeline fields in one table): RED FLAG.** If raw files are the source of truth for pipeline tables, those tables can be dropped and regenerated at any time. A user-entered field living there is lost on regeneration.

   If mixing is detected: explain the principle, suggest the pattern (user config in a separate table linked by natural key, e.g. `account_id + external_id`), and flag it in the Architecture Risk Assessment.
6. **Logging and observability.** What business events should be logged? What failure conditions? Any personal data that must never reach a log line (customer names, addresses, emails, phone numbers)? Any new alarms?
7. **Feature flags.** Default is no flag; add one only when the human decides (core ADR-004).
8. **Second surfaces.** Does the same data or calculation appear elsewhere (a report, an export, an API, an agent tool)? If so, plan to reuse one service function so the numbers cannot drift between surfaces.

### ADR Proposals (REQUIRED)

Per core ADR-004 ("ADRs come out of every cycle"), the agent owns proposing ADR work; the human only approves. Before the sweeps:

1. From the registry rows and the ADR files read in Phase A, list each decision made in this conversation that changes, extends, or contradicts an existing ADR. Propose an **update** to that ADR (`/adr-update`).
2. For each new decision with no home, propose a **new ADR** (`/adr-create`) only if it is a real decision: a technology choice, a boundary, a constraint, a trade-off, or a pattern others must follow. A bug fix, a new field, or a copy change gets no ADR.
3. Present the list ("ADR proposals: update ADR-NNN because ..., create a new ADR for ..."), or say "ADR proposals: none, no architectural decisions in this feature."
4. Every approved proposal becomes a row in the plan's `## ADRs to Update or Create`. Override rows from the sweep below are added there too. The ADRs are written on the same branch, during the Post-Development Checklist, while this conversation is still in context.

### Conflict & Duplication Sweep (REQUIRED)

Run this before the Deploy Safety Sweep. It is not optional. Per core ADR-001 "Overriding an ADR" and core ADR-004, every feature MUST be checked for ADR contradictions and tool duplication, and every override MUST be consciously consented to by the user.

**Step 1: ADR contradiction check.** For each relevant ADR loaded in Phase A, walk through the proposal and ask: does anything contradict a rule in this ADR? Examples: proposing to log a customer email when your logging ADR forbids personal data in logs; proposing string-built SQL when your database ADR requires bound parameters; proposing a manual console change when your infrastructure ADR requires everything as code.

If a contradiction is found, surface it explicitly:

> **ADR Conflict Detected**
> Proposal: {what user wants}
> Contradicts: ADR-{id}: {specific rule}
> This is a deliberate override. To proceed you must:
>  1. Acknowledge the contradiction
>  2. State the business/technical reason for overriding
>  3. Commit to updating ADR-{id} in the same PR as the feature

Then use `AskUserQuestion`:
- **Proceed with override**: record the override
- **Change approach to comply with ADR**: return to ideation
- **Need to think**: pause

**Step 2: Chosen Tools duplication check.** Read the `## Chosen Tools` tables (root and touched areas). For every new library, framework, or service proposed, check whether an existing entry already covers that category. Example:

> **Existing Tool Already Chosen**
> Proposal: add `chart-lib-b` for a weekly bookings chart
> Existing choice: `chart-lib-a` (root AGENTS.md -> Chosen Tools -> ADR-0NN)
> Default recommendation: use the existing tool.
> Override requires an explicit reason AND an ADR update.

Same three-option `AskUserQuestion` as above.

**Step 3: Record all overrides.** Every consented override (ADR contradiction or Chosen Tool duplication) goes into the plan's `## Deliberate ADR Overrides` section (Phase D). Each override also gets a row in `## ADRs to Update or Create`. If none occurred, that section must still exist and say exactly: `None. Feature complies with all relevant ADRs and Chosen Tools.`

**Step 4: If no conflicts found**, state explicitly: "Conflict sweep: clean, no ADR contradictions or tool duplications detected." Never skip silently; the user needs to know the check ran.

### Deploy Safety Sweep

Before signaling readiness, explicitly review the feature for **breaking database changes**. Required, not optional.

> "Before we finalize, let me check if this feature has any breaking database changes that would affect how we deploy."

**Classify all schema changes:**

| Category | Examples | Deploy Impact |
|----------|----------|---------------|
| **Safe** | Add nullable column, add table, add index (concurrently), add column with default | Deploy together with code |
| **Breaking** | Drop column/table, rename column/table, change column type, add NOT NULL to existing column | Requires expand-contract (2 PRs) |
| **Data Migration** | Backfill existing rows, restructure data across tables, populate new table from old | Separate one-shot job after deploy |

**If breaking changes exist**, structure the plan with deploy boundaries:
- Implementation phases 1..N: all new code + expand migrations (add new columns/tables, dual-write)
- A clearly marked **Deploy Boundary**: PR 1 ends here, deploy and verify
- Cleanup phase: contract migrations (drops, renames) in PR 2

**If no breaking changes:** "No breaking schema changes, single deploy."

Present the classification to the user before plan mode.

### Architecture Risk Assessment

Classify the feature's architectural risk so less technical developers know when to seek engineering review.

| Risk Category | Trigger Examples | Why It Matters |
|---|---|---|
| **Database schema** | New tables, column modifications, migrations | The data model is foundational; mistakes are expensive |
| **API surface** | New public routes, changed auth boundaries | Security and contract implications |
| **Third-party integrations** | New external APIs, webhooks, OAuth flows | Long-term maintenance, lock-in, cost |
| **AI/ML integration** | Model calls, prompt engineering | Cost scaling, compliance, non-determinism |
| **Infrastructure** | New cloud resources, containers, scheduled jobs | Cost and operational burden |
| **Cross-cutting changes** | Auth, middleware, data-isolation rules, shared utilities | High blast radius |
| **Data architecture mixing** | User-settable fields in pipeline tables | Breaks the rebuild-from-raw guarantee |

**If ANY category is triggered:**

1. Say: "This feature touches **{risk categories}**. I recommend asking the lead architect (or your team's review channel) for an engineering review before or during development. This is a recommendation, not a requirement."
2. Generate a copy-pasteable request with these headings: `## Engineering Review Request` (Feature, Branch, Developer), `### What's being built` (2-3 sentences), `### Why this needs review` (one line per risk category, specific to THIS feature), `### Key questions for engineering`, `### Relevant ADRs`, `### Complexity` (level and areas).
3. Ask via `AskUserQuestion`: "Would you like to send this for engineering review?" -> **Yes, I'll send it** (record "Requested") / **Skip for now** (record "Skipped").
4. Record the status and the request in the plan's optional `## Engineering Review` section. `/land` checks it later.

**If NO category is triggered:** note "No architectural risk flags, engineering review not needed."

### Signal Readiness

When the feature is well-defined (problem clear, scope bounded, key decisions made, approach sketched), suggest: "I think we have enough to write the development plan. Ready to go into plan mode?"

---

## Phase D: Write the Plan

When the user enters plan mode, write the development plan from the canonical template, `docs/templates/plan.md` (the kit's `templates/plan.md`; core ADR-004 lists the same sections). If the repo copy exists, read it and use it; it wins over the copy below. The copy below reproduces the template exactly so the skill works before the template is installed.

How to fill it:

- **Required sections (1-14)**: always present, in this order, by these names. A section that does not apply says so in one line.
- **Optional sections**: Engineering Review (when the risk assessment triggered), Relevant Skills, Feature Flags Introduced (only when the human decided to add a flag), Live Verification. Leave them out otherwise. As Built stays out until `/plan-capture` writes it.
- **Branch**: from Phase B, in the frontmatter and the `**Branch:**` line.
- **Deliberate ADR Overrides**: every consented override from the sweep, or exactly `None. Feature complies with all relevant ADRs and Chosen Tools.`
- **Required Patterns**: copy the relevant rows from core ADR-004's Required Patterns stack profile (only the areas this feature touches), then add feature-specific patterns. Do not keep a second stack profile here.
- **Deploy Safety Classification**: from the Deploy Safety Sweep.
- **ADRs to Update or Create**: the approved ADR proposals plus every override row.
- **Post-Development Checklist**: copy word for word. Do not edit it.
- **Agent Quick Start**: enough for a fresh agent.

````markdown
---
status: Planning
date: YYYY-MM-DD
branch: feature/{topic}
related-adrs: [NNN, NNN]
---
<!--
DEVELOPMENT PLAN TEMPLATE (core ADR-004). This file is the CANONICAL spec of plan sections.
Installed in your repo at docs/templates/plan.md. /plan-ideate writes plans from it,
/plan-harden audits against it, /plan-capture updates it, /land checks it.

Save the approved plan as docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md.
That file is the plan of record; /plan-capture moves it to archived/ when the work lands.

REQUIRED sections (numbered 1-14) appear in this order. If one does not apply, write one line
saying so. Never delete a required section, and never delete Deliberate ADR Overrides.
OPTIONAL sections are marked "(optional)". Keep them in the position shown, or leave them out.
Guidance comments may be deleted once the plan is approved.
-->

# {Feature name}: Development Plan

## Summary

<!-- 1. REQUIRED. 2-3 sentences: what we are building, for whom, and why now. -->

**Branch:** `feature/{topic}`

## Complexity Assessment

<!-- 2. REQUIRED. Areas touched (backend, database, frontend, pipeline, infrastructure, integrations)
     and a level. Low = 1-2 areas, Medium = 3, High = 4-5, Very High = 6+ (consider splitting). -->

**Level:** {Low | Medium | High | Very High} ({N} areas)

- **{Area}:** {what changes} ({ADR-NNN})

## Engineering Review (optional)

<!-- Include when the architecture risk assessment triggered a category (schema, public API,
     third-party integration, AI inference, infrastructure, cross-cutting code). -->

**Risk categories triggered:** {list}
**Review status:** {Requested | Skipped | Not needed}
{copy-paste review request, if Requested or Skipped}

## Relevant ADRs

<!-- 3. REQUIRED. The executing agent MUST read these before writing code. -->

| ADR | What it governs | Key rules for this feature |
|-----|-----------------|----------------------------|
| ADR-{NNN} | {scope} | {rule} |

## Deliberate ADR Overrides

<!-- 4. REQUIRED, NEVER omitted. Every row needs an edit to the named ADR file in the same PR; /land blocks otherwise.
     With no overrides, replace the table with exactly:
     None. Feature complies with all relevant ADRs and Chosen Tools. -->

| ADR / Chosen Tool | Rule being overridden | Reason | ADR file to update |
|-------------------|-----------------------|--------|--------------------|

**Conflict sweep:** {clean | N overrides consented above}

## Relevant Skills (optional)

| Skill | When to use during development |
|-------|--------------------------------|

## Scope

<!-- 5. REQUIRED. -->

### In Scope
- {item}

### Out of Scope (do not build)
<!-- What stops the agent from over-building. Be explicit. -->
- {item}

## Feature Flags Introduced (optional)

<!-- Only when the human decided to add a flag (default is no flag, core ADR-004).
     Otherwise leave this section out. -->

| Flag name | Type | Why | Owner |
|-----------|------|-----|-------|

## Implementation Phases

<!-- 6. REQUIRED. Concrete changes per phase. If there are breaking schema changes, insert the Deploy Boundary line between phases. -->

### Phase 1: {name}
- {change}

### Phase 2: {name}
- {change}

<!-- If needed, replace this comment with the line:
**DEPLOY BOUNDARY: PR 1 ends here. Deploy and verify before Phase N.** -->

## Required Patterns

<!-- 7. REQUIRED. Copy the relevant rows from core ADR-004's Required Patterns stack profile
     (only the areas this feature touches), plus feature-specific patterns. -->

### {Database | API routes | Frontend | Data pipeline | Infrastructure | Logging}
- {pattern} ({ADR-NNN})

## Deploy Safety Classification

<!-- 8. REQUIRED. Every migration: Safe (add nullable column/table/index), Breaking (drop/rename/type change/NOT NULL on existing),
     Data Migration (backfill, run after deploy). -->

| Migration | Category | Deploy phase |
|-----------|----------|--------------|

**Deploy Boundary:** {where PR 1 ends and PR 2 begins | N/A, single deploy | No schema changes}

## Tests to Write

<!-- 9. REQUIRED. Derived from the phases: new route = auth boundary test; new table = isolation/constraint test;
     new calculation = known-answer test; new page = render test; new pipeline step = fixture-based transform test. -->

| Test | File | What it validates | Related ADR |
|------|------|-------------------|-------------|

## Logging

<!-- 10. REQUIRED. -->

| Event | Level | Structured fields | Notes |
|-------|-------|-------------------|-------|
| {business event} | INFO | {fields} | |
| {failure condition} | ERROR | {fields} | |

**PII:** {fields that could carry customer PII and how they are handled | No PII in this data flow}
**Alerts:** {new alerts | none}

## ADRs to Update or Create

<!-- 11. REQUIRED. Proposed during /plan-ideate from docs/adr/REGISTRY.md, only for real decisions.
     Include every Deliberate ADR Overrides row. /land checks each row has a matching ADR file change. -->

| ADR | Change needed | Why |
|-----|---------------|-----|

## Post-Development Checklist

<!-- 12. REQUIRED. Copied word for word from core ADR-004. Do not edit. -->

The executing agent MUST complete ALL of these after implementation, in order:

1. **Write tests** listed in Tests to Write. Verify they pass.
2. **Create or update ADRs** listed in ADRs to Update or Create (`/adr-create`, `/adr-update`), including every Deliberate ADR Overrides row.
3. **Audit ADR compliance.** Run `/adr-audit` on the changed files.
4. **Review.** Run `/review-team` and fix every Act Now finding. Record Plan For Later items in this plan.
5. **Run tests** for every touched area per the repo's test-execution model (core ADR-002). CI runs the full suite.
6. **Fix test failures** and re-run until green.
7. **Capture.** Run `/plan-capture` to update this plan with what was built and move it to `docs/developer/{slug}/archived/`.
8. **Land.** Run `/land` to verify, commit, push, and open the PR into the integration branch. Make no commits before this step.

## Live Verification (optional)

<!-- 2-4 named, concrete checks a human (or CI) runs after deploy. -->

- [ ] {e.g. app: the new page shows data for at least one account}
- [ ] {e.g. logs: no ERROR lines from the new code path in 15 minutes}

## Landing Criteria

<!-- 13. REQUIRED. /land maps its check results onto these boxes. -->

- [ ] Every test in Tests to Write exists and passes
- [ ] Every row in ADRs to Update or Create has a matching ADR file change on this branch (or a recorded reason)
- [ ] Every Deliberate ADR Overrides row has a matching edit to the named ADR file on this branch
- [ ] `/adr-audit` and `/review-team` ran; no Act Now or critical findings remain
- [ ] Tests for touched areas were run and pass
- [ ] This plan was updated by `/plan-capture` and lives in `docs/developer/{slug}/archived/`

## Agent Quick Start

<!-- 14. REQUIRED. Enough for a fresh agent to execute without a human. -->

- **Read first:** {ADR files, area AGENTS.md files}
- **Files to load:** {paths}
- **Skills to use:** {skill names}
- **Areas to explore:** {folders}

## As Built (optional until capture)

<!-- Written by /plan-capture at the end of development; required in an archived plan.
     During planning, leave it out or write "Not built yet." -->

- **What was built:** {summary, per phase: Done | Partial | Dropped}
- **Decisions made during development:** {choice, alternatives, reason}
- **Deviations from the plan:** {what changed and why | none}
- **ADR changes:** {ADR files created or edited}
- **Plan For Later (from /review-team):** {items | none}
- **Landing Criteria results:** {met / unmet, with reasons}
````

### Save on approval

When the human approves the plan, save it to `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md` (today's date, the topic in kebab case). That file is the plan of record: `/plan-harden`, `/review-team`, `/plan-capture`, and `/land` all look there first. Plan mode's own copy in `.claude/plans/` or `~/.claude/plans/` is only the fallback. `~/.claude/plans/` is shared by every project on the machine: copy only the plan the human just approved in this session, and never any other file from that folder without showing the human its path and first heading and getting a yes. Tell the human the path, and say that the agent will now run `/plan-harden` before writing code.

### Critical Rules for the Plan

1. **Every plan MUST include the Post-Development Checklist, word for word.** It is what makes the executing agent do the wrap-up work automatically, ending with `/land`.
2. **Every plan MUST include Tests to Write.** Tests are not an afterthought.
3. **Every plan MUST reference relevant ADRs and list the ADRs to update or create.**
4. **Every plan MUST include Deliberate ADR Overrides**, either populated with consented overrides or reading exactly `None. Feature complies with all relevant ADRs and Chosen Tools.` It cannot be omitted.
5. **No ad-hoc commits.** The executing agent commits only through `/land`, the last checklist step.

---

## Principles

1. **ADRs are the source of truth.** Reference them during ideation, list them in the plan; the executing agent reads them first.
2. **Product first, technical second.** Understand the problem before designing the solution.
3. **Don't invent decisions.** Capture what the user decides, challenge constructively, never override.
4. **Explicit beats implicit.** Tests, ADR updates, and review steps are in the plan, not assumed.
5. **The plan is the contract.** What's in the plan is what gets built; nothing more, nothing less.
