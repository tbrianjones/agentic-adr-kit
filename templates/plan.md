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
