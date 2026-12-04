---
name: plan-harden
description: Audits an existing development plan against the canonical plan template (docs/templates/plan.md) and patches in missing sections (complexity, overrides, required patterns, deploy safety, tests, ADR updates, post-dev checklist, landing criteria, agent quick start). Never changes what the plan says to build. Run by the agent on every approved plan before code. Use when user mentions harden plan, harden, check plan, plan quality, apply best practices, plan audit, or has a plan from plan mode or a debugging session that skipped ideation.
argument-hint: "[optional-plan-file-path]"
allowed-tools: Read, Glob, Grep, Edit, Write, Agent, AskUserQuestion, Bash(git status *), Bash(git log *), Bash(git diff *), Bash(git branch --show-current), Bash(git config user.name)
---

# Plan: Harden

Source: core ADR-004 (Plan Lifecycle).

Audit a development plan against the canonical plan template and patch in the sections that are missing. Never modifies implementation phases; only adds what is missing.

Typical use: the agent runs this automatically on every approved plan before writing code, including plans from `/plan-ideate`. The human may also run it on a plan from plain plan mode, a debugging session, a pasted spec, or an older template.

## Who is running it

| Caller | Behavior |
|---|---|
| **The agent** (normal case, after the human approves a plan) | Patch missing sections automatically. Ask the human ONLY about rows marked `NEEDS USER DECISION` |
| **The human** ("harden it", `/plan-harden`) | Show the hardening report first, confirm, then patch |

## Arguments

- `$ARGUMENTS`: Optional path to the plan file. If empty, find it (Step 1).

---

## Step 1: Find the Plan

If `$ARGUMENTS` provides a path, use it. Otherwise look in this order (core ADR-004, "Finding the plan"):

1. `docs/developer/{slug}/active/*.md`: the newest file matching the branch or topic. Resolve `{slug}` per core ADR-001 (Developer Identity table in root `AGENTS.md`; ask if no match). Then `docs/developer/*/active/`, then `docs/developer/{slug}/archived/` for a plan already captured.
2. `.claude/plans/*.md`, then `~/.claude/plans/*.md` (Claude Code's plan-mode default): the most recently modified.

`~/.claude/plans/` is shared by every project on the machine: before using a file from it, show the human its path and first heading and get a yes, and never copy one into the repo without that yes. Repo locations need no confirmation.

Name the file you used. If none is found, say so plainly and stop:
> "No plan file found in docs/developer/{slug}/active/, docs/developer/*/active/, docs/developer/{slug}/archived/, .claude/plans/, or ~/.claude/plans/. Run /plan-ideate, or enter plan mode first."

If the plan came from a fallback location, tell the human it should be saved as `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md` and offer to do that after patching.

## Step 2: Load the Spec

Read the canonical section list:

```
Read: docs/templates/plan.md        (installed copy; wins)
Fallback: templates/plan.md         (the kit's copy, if the repo has not installed it yet)
```

Extract every `## ` heading in order, and note which are REQUIRED (numbered 1-14) and which are marked `(optional)`. Copy the Post-Development Checklist text and the Landing Criteria list from the template; they are inserted word for word. Do not keep a second copy of the list in this skill, and do not read it from `/plan-ideate`.

At the time of writing, the required sections are (orientation only; the template wins): Summary, Complexity Assessment, Relevant ADRs, Deliberate ADR Overrides, Scope, Implementation Phases, Required Patterns, Deploy Safety Classification, Tests to Write, Logging, ADRs to Update or Create, Post-Development Checklist, Landing Criteria, Agent Quick Start. Optional: Engineering Review, Relevant Skills, Feature Flags Introduced, Live Verification, As Built.

For Required Patterns, also read core ADR-004's "Stack profile (fill in for your stack): Required Patterns" (`docs/adr/*/004-plan-lifecycle.md`). It is the only copy of the stack profile.

## Step 3: Audit the Plan

Read the plan file. For each required section, check for its heading or clearly equivalent content (an older name such as "Logging & Observability" counts as Logging; do not rename it).

Then spawn one Explore agent to analyze the implementation phases:

**Agent: Implementation Analysis**
- Read the plan's implementation phases
- Search the codebase for the files that would be touched, and read each touched area's `AGENTS.md`
- Identify:
  - **Areas touched** (backend, database, frontend, pipeline, infrastructure, integrations) -> feeds Complexity Assessment
  - **Schema migrations** (new tables, column changes, drops, renames, backfills) -> feeds Deploy Safety Classification
  - **New API routes** -> need auth boundary tests
  - **New tables** -> need data-isolation tests (if you separate accounts or owners)
  - **New frontend pages** -> need render tests
  - **New pipeline steps** -> need fixture-based transform tests and raw-storage-before-transform
  - **New libraries or services** -> check against the `## Chosen Tools` tables; a duplicate is an override that belongs in Deliberate ADR Overrides
  - **ADRs that apply** -> from `docs/adr/REGISTRY.md` (rows: # | Folder | Title | Status), then the ADR files themselves for their rules
  - **Stack profile subsections** in core ADR-004 that apply -> feed Required Patterns
  - **Files, ADRs, skills, folders** a fresh agent would need -> feed Agent Quick Start
- Return structured findings

## Step 4: Build the Report

```
## Plan Hardening Report

**Plan:** {plan file path} (found in {location})
**Spec:** {docs/templates/plan.md | kit templates/plan.md}

### Section Audit
{OK or MISSING} Summary
{OK or MISSING} Complexity Assessment       {if missing: "N areas touched: ..."}
{OK or MISSING} Relevant ADRs               {if missing: "Areas map to ADRs: XXX, YYY"}
{OK or MISSING} Deliberate ADR Overrides    {if missing: "N possible conflicts" or "will add the None line"}
...                                         (one line per required section, in template order)
{OK or MISSING} Agent Quick Start

### Proposed Additions
{the actual content that will be added}

### NEEDS USER DECISION
{possible ADR conflicts, flag questions, or "none"}
```

Never resolve a possible ADR conflict yourself. List it in the proposed Deliberate ADR Overrides table with the reason column marked `NEEDS USER DECISION`. Consent to an override belongs to the human (core ADR-001, "Overriding an ADR"). With no conflicts, the section reads exactly: `None. Feature complies with all relevant ADRs and Chosen Tools.`

- **Run by the agent:** patch at once (Step 5). Show the report afterward. If there are `NEEDS USER DECISION` rows, ask about them with `AskUserQuestion` and do not start development until they are answered.
- **Run by the human:** show the report, then use `AskUserQuestion`: "Patch these sections into the plan?"

## Step 5: Patch the Plan

Edit the plan file to insert each missing section at its position in the template's order: after the nearest preceding section that exists, before the nearest following one. Add an optional section only when it applies (Engineering Review when a risk category is triggered, Feature Flags Introduced only after the human approves a flag).

- If a section already exists, even partially, do NOT overwrite it. Skip it.
- Never touch Implementation Phases.
- The Post-Development Checklist and the default Landing Criteria are inserted word for word from the template.
- If the plan has none of the post-development sections, append them all at the end in template order.
- One pass, one file edit.

## Step 6: Confirm

```
Plan hardened. Added {N} sections to {plan file path}.
Open decisions: {list of NEEDS USER DECISION rows, or "none"}
Start development; the Post-Development Checklist handles the rest.
```

---

## Principles

1. **Reference, don't reproduce.** The spec is `docs/templates/plan.md`; this skill reads it every time.
2. **Never touch implementation.** Only add missing sections; never modify what the plan says to build.
3. **Additive only.** If a section exists, even partially, leave it alone.
4. **Humans consent to overrides.** Detect and record; never decide.
5. **Fast.** One agent, one file edit, about a minute.
