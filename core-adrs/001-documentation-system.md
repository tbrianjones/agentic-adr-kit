---
id: 001
title: Documentation System
status: Accepted
date: 2026-11-09
tags: [documentation, adr, agents-md, skills, docs-generate, diagrams]
impact: high
supersedes: []
depends_on: []
---

# Context

AI coding agents do most of the development work in this repository. They need structured, actionable documentation to understand the rules and constraints of the codebase. A standard README describes a project to a human; it does not tell an agent what it must never do in `db/` or which library already owns charting.

Documentation must also work across several AI coding tools (Claude Code, GitHub Copilot, Cursor, OpenAI Codex, Gemini CLI) while still using Claude Code features such as Skills.

This process was built and refined on a large production SaaS codebase.

The hardest problem is drift. Docs written by hand drift from code. Docs regenerated from code lose any knowledge that was never written down anywhere authoritative. This ADR sets up one source of truth (ADRs) and a regeneration pipeline that reads from it.

# Decision Drivers

- Agents need explicit rules, not prose descriptions
- Documentation must be regeneratable from code plus ADRs
- No duplication between parent and child documentation (one deliberate exception: Critical Rules)
- ADRs capture the "why" permanently; generated docs describe the "how" and can be thrown away and rebuilt
- Skills give progressive disclosure of procedures, loaded only when needed
- Cross-platform compatibility with multiple AI coding tools
- Knowledge that lives only in a generated doc must not be silently deleted by the next regeneration

# Decision

Adopt an ADR-centric documentation system: ADRs are the source of truth, AGENTS.md files carry rules into each code area, Skills carry procedures, and a `/docs-generate` pipeline regenerates AGENTS.md and README.md from ADRs plus code.

## ADRs are the source of truth

ADRs in `docs/adr/{domain}/` are authoritative. They are not suggestions. Every other document either derives from them (AGENTS.md, README.md, generated skills) or is explicitly lower trust (plans, reference material).

## ADR dual purpose

ADRs serve two functions, in the same MADR format, and both feed Agent Rules into the doc pipeline:

1. **Architectural decisions:** technology choices, patterns, constraints (for example: authentication provider, database strategy, logging policy, how raw files from external data sources are stored before transform).
2. **Product page specifications:** page-level ADRs that define a page's structure, data requirements, API contracts, and agent rules (for example: a bookings page, an appointments list page).

Page ADRs are not feature specs. They are decisions about how a page integrates with the platform: auth, data pipeline, calculations, and what the page must never re-derive on its own.

## Overriding an ADR

Any change that contradicts an ADR rule, or introduces a new tool, library, or pattern in a category where a Chosen Tool already exists, is a **deliberate override** and MUST follow this process:

1. **Surface during ideation.** `/plan-ideate` runs a conflict sweep: it reads the relevant ADRs and the `## Chosen Tools` tables in root and local `AGENTS.md`, presents any contradiction explicitly, and requires conscious consent from the human before proceeding.
2. **Record in the plan.** Every override appears in the plan's `## Deliberate ADR Overrides` section with four columns: ADR or tool being overridden, the specific rule, the business or technical reason, and the ADR file to update.
3. **Update the ADR in the same PR.** The overridden ADR file MUST be edited on the same branch: codify the new rule, add an exception clause, or deprecate the old decision. `/land` blocks the commit if a declared override has no matching ADR file change.
4. **Never silent.** An override that is not called out in ideation, not recorded in the plan, or not accompanied by an ADR update is a process violation, not a judgment call.

Why: ADR drift is the single largest source of architectural decay in AI-assisted codebases. Every "we'll fix the ADR later" becomes "we have conflicting rules everywhere."

## Skill philosophy

**Skills are for procedural workflows only, not reference documentation.**

A skill is a step-by-step process with a clear start, middle, and end. Reference content (coding patterns, rules, constraints, examples) belongs in AGENTS.md, which auto-loads when an agent enters a directory.

Why the split matters:
- Skill discovery is unreliable: agents often work without loading the relevant skill
- AGENTS.md auto-loads when entering a directory, so it has no discovery problem
- Procedures benefit from explicit invocation ("I need to add a database table")
- Rules should be ambient: always present when working in an area

| Content type | Location | Example |
|---|---|---|
| Step-by-step workflow | Skill | "Add a database table" (6-step checklist) |
| Recovery procedure | Skill | "Reset a local Docker stack that will not start" (`recover-local-stack`) |
| Coding patterns | AGENTS.md | Auth middleware code example |
| Constraints and rules | AGENTS.md | "Never log customer PII" |
| File conventions | AGENTS.md | Naming patterns, directory structure |

**ADRs declare generated skills explicitly.** An ADR with a `# Generated Skills` section produces skills. Most ADRs have no procedure; their content flows into AGENTS.md instead.

**Hand-authored skills are equally legitimate.** A skill written directly in `.claude/skills/` with no ADR behind it is not an orphan. Generation never regenerates it, never proposes deleting it, and never reports it as a finding. "Stale" is reserved for a skill whose declaring ADR *dropped* its `# Generated Skills` entry: one that used to be generated and no longer is. In a mature repo, many skills are hand-authored.

**A `# Generated Skills` declaration is a build instruction.** An ADR may declare several skills; generation creates one folder per declared `### /verb-noun`. Never declare a skill for unbuilt future work: that produces empty phantom folders.

**Skill naming:**
- ADR-generated: the ADR declares the skill as a `### /{verb-noun}` heading followed by numbered steps (template: `docs/templates/adr.md`). Generation names the folder `{NNN}-{verb-noun}/`, adding the ADR number as a prefix (for example `### /add-database-table` in ADR-021 becomes `021-add-database-table/`). The prefix groups related skills in listings. The core ADRs (001-004) declare none.
- Hand-authored: `{skill-name-slug}/` with no numeric prefix (for example `plan-ideate/`). The prefix means "generated from this ADR"; a skill with no ADR must not claim one.
- Names are action-oriented (verb-noun). Skills stay under ~500 lines; push detail into reference files beside `SKILL.md`.

**Description formula (critical for discovery).** The agent scans skill descriptions at startup to decide relevance:

```
{Workflow description in third person}. Use when user mentions {comma-separated keywords}.
```

**Skill format:**

```yaml
---
name: {NNN}-{verb-noun}
description: |
  {1-2 sentence workflow description}.
  Use when user mentions {keywords}.
---
# {Skill Title}

Source: [ADR-{id}: {title}](../../../docs/adr/{domain}/{filename})

## When to Use
## Workflow
1. **Step 1**: {action}
## Verification
## See Also
```

Generated skills skip human approval during generation because they derive directly from authoritative ADRs.

## Docs folder structure

- `docs/adr/{domain}/`: ADRs, the source of truth. Organized into domain folders (for example `dev-process/`, `database/`, `data-pipeline/`, `frontend/`, `security/`, `cloud/`). The canonical list of every ADR and every claimed number is `docs/adr/REGISTRY.md` (core ADR-003).
  - Early in a project, ADRs may be edited in place via `/adr-update`. As the codebase matures, superseding becomes the norm.
- `docs/templates/`: the kit's templates (`adr.md`, `plan.md`, `AGENTS.root.md`, `AGENTS.area.md`, `README.area.md`). They live outside `docs/adr/` so the numbering check never sees them. Anything that cites a template uses this path.
- `docs/reference/{topic}/`: long-lived reference material by topic (runbooks, research, vendor notes). Generally accurate, may drift.
- `docs/developer/{slug}/active/`: a developer's working documents for ongoing work. Should reflect current state but may drift.
- `docs/developer/{slug}/archived/`: **historical records only.** Point-in-time plans kept for context. May be badly out of date.

**Folder trust levels (agents read this table):**

| Folder | Trust level | Agent guidance |
|---|---|---|
| `docs/adr/` | **Source of truth** | Always follow ADR rules |
| `docs/developer/*/active/` | Current but may drift | Verify against actual code |
| `docs/reference/` | Generally accurate | Cross-reference if critical |
| `docs/developer/*/archived/` | **Historical only** | Never treat as current guidance |

**File naming:**
- Every file in `docs/developer/*/active/`, `docs/developer/*/archived/`, and `docs/reference/` starts with its creation date: `{YYYYMMDD}-{topic-kebab-case}.md`
- AI-generated files add an agent suffix: `{YYYYMMDD}-{topic-kebab-case}-{agent}.md`, where agent is `claude`, `gemini`, `copilot`, etc. (lowercase)
- Archiving: `/plan-capture` moves a finished plan straight into `docs/developer/{slug}/archived/`, or into an existing matching `archived/YYYYMM-{topic-kebab-case}/` subfolder, with no approval step. Human approval is needed only to create a NEW subfolder: the agent proposes the name, waits, then moves related documents together.

**Developer slug (this ADR owns the rule):** `{slug}` is resolved like this, by every skill and agent that writes under `docs/developer/`:
1. Read the Developer Identity table in root `AGENTS.md`.
2. Match `git config user.name` against it.
3. If there is no table, no matching row, or the name is empty: ASK the human for the slug and offer to add the row to the table.

Never guess silently (no "lowercased last name" fallback) and never hard-code one developer's slug.

## AGENTS.md is the cross-platform standard

AGENTS.md is the source of truth for agent instructions. Every supported tool reads AGENTS.md hierarchically. Platform files exist only so each tool discovers AGENTS.md:

| Tool | Root | Subdirectories | How it works |
|---|---|---|---|
| Claude Code | `CLAUDE.md` containing `@AGENTS.md` | `{area}/CLAUDE.md` containing `@AGENTS.md` | Loads CLAUDE.md on startup and on entering an area; the `@` reference loads AGENTS.md |
| Gemini CLI (optional) | `.gemini/settings.json`, only if your team uses Gemini CLI | Auto-discovers via config | `{"context": {"fileName": ["AGENTS.md"]}}` |
| OpenAI Codex | `AGENTS.md` (native) | Native hierarchy | Walks the tree, concatenates AGENTS.md files |
| GitHub Copilot | `AGENTS.md` (native) | Native hierarchy | Follows the AGENTS.md standard |
| Cursor | `AGENTS.md` | Reads AGENTS.md | `.cursor/rules` optional |

**Why `@AGENTS.md` references and not symlinks:** Gemini CLI blocks symlinks for security, Codex has symlink bugs, and a real file with an `@` reference is self-documenting.

**Output structure:**

```
repo/
├── CLAUDE.md                 # "@AGENTS.md" only
├── AGENTS.md                 # Universal rules, Chosen Tools, pointers to REGISTRY.md and .claude/skills/
├── README.md                 # Human onboarding
├── .claude/
│   ├── skills/{name}/SKILL.md
│   └── docs-generation-metadata.json
├── docs/adr/REGISTRY.md
├── docs/templates/           # adr.md, plan.md, AGENTS.root.md, AGENTS.area.md, README.area.md
└── {area}/
    ├── CLAUDE.md             # "@AGENTS.md" only
    ├── AGENTS.md             # Area rules (from ADRs + code patterns)
    └── README.md             # Architecture diagram, files, examples
```

## /docs-generate

`/docs-generate` regenerates AGENTS.md, README.md, and generated skills from ADRs plus code. It uses a plan file as the contract between agent and human.

**Phase 0: ADR backfill audit.** Generation writes docs *from ADRs*, so any doc content with no ADR behind it is deleted on the next run. Without a counterweight, drift is a one-way ratchet: knowledge accumulates in docs between runs and is destroyed by the next one. Phase 0 closes the loop. Before anything is generated, `docs-adr-backfill-auditor` agents compare every AGENTS.md and README.md against `docs/adr/` and classify each block:

| Verdict | Meaning |
|---|---|
| `migrate` | Load-bearing, and no ADR covers it: propose an ADR amendment |
| `correct` | An ADR covers it, but the ADR is WRONG: propose a correction |
| `drop (stale)` | No longer true |
| `leave` | Covered already, or legitimately area-local |

Agents propose; a human lands the amendments; generation then reproduces the knowledge legitimately. Most blocks should come back `leave`. A batch that proposes a large share of one file as `migrate` (for example, more than about a quarter) has probably misread the filter.

**Phase 1: Plan.** `docs-planner` analyzes the codebase and writes a human-readable plan file (`docs/developer/{slug}/active/YYYYMMDD-docs-generate-plan.md`) with checkboxes for approval: areas, tech stacks, generation order (deepest first), and code-vs-ADR mismatches. In incremental mode it marks each area stale, fresh, or new.

**Phase 2: Generate.** Generator agents (parallel) write skills, area README.md and AGENTS.md (batches of up to 5 areas at one depth), and root docs last. In incremental mode only stale or new areas regenerate; root always regenerates. Existing docs are read as input (informed regeneration) but output is freshly synthesized, not patched.

**Phase 3: Review.** `docs-reviewer` validates the regenerated files against this ADR. In incremental mode it also spot-checks 2-3 fresh areas for drift.

**Phase 4: Harmonize.** Two passes so each agent's context stays bounded:
1. **Vertical:** one `docs-vertical-harmonizer` per subtree removes parent/child redundancy and elevates shared patterns, preserving Critical Rules.
2. **Horizontal:** one `docs-horizontal-harmonizer` adds cross-area dependency sections and processes root-level changes.

**Incremental mode.** When `.claude/docs-generation-metadata.json` exists from a previous run, `/docs-generate` runs incrementally by default: only areas with code changes, ADR changes (by content hash), or mapping changes regenerate. The first run (no metadata) is always full. When the metadata's `last_full_date` is over 30 days old, the plan defaults to a full run (the human may override it in the plan file); when `last_full_date` is over 60 days old, incremental mode is disabled until a full run completes. The human can force a full run with a plan-file checkbox at any time. Incremental runs cost much less than full runs. The CI freshness check (`scripts/check_docs_freshness.py`) fails every PR once docs are over 30 days old; when it fires, a human runs `/docs-generate`, and agents do not run it on their own to turn a PR green.

**Code validation.** For each area, a subagent reads real code, extracts patterns, and cross-references them against applicable ADR rules. Mismatches are flagged for human review, never silently "fixed" in either direction.

## Design principles

- ADRs are sacred: reference them, never duplicate them
- Single writer per file: one agent produces all of a file's content
- Parent reference chain: children reference parents and never repeat them (except Critical Rules)
- **Line budgets are warn-only, never blocking:** root AGENTS.md about 300 lines, area AGENTS.md about 200. A budget prompts cleanup; it must never justify deleting content. These are *attention* budgets, not token budgets: published guidance puts reliable instruction-following around 200 lines, with rules starting to drop past ~80 and large blocks ignored past ~200. If an AGENTS.md is over budget, split it into sub-folder AGENTS.md files or link to the ADR instead of restating it.
- Skills under ~500 lines
- Git is the staging area: files are written directly, review with `git diff`
- Informed regeneration: read existing docs, synthesize fresh output

**What goes in an AGENTS.md:** code examples for common patterns, constraints written as rules with a short rationale and the source ADR ("Never log customer PII, per ADR-0XX"), file conventions, and links to ADRs for detail. Enough to be useful, not exhaustive.

## Critical Rules (intentional redundancy)

The "no duplication" principle has one exception: a very small set of safety-critical rules that must survive context compaction in long sessions. These are deliberately repeated in child AGENTS.md files, marked with `<!-- CRITICAL -->`, and the harmonizer never removes them. The batch generator reads this table to know which rules to include.

### Stack profile (fill in for your stack): Critical Rules table
<!-- STACK PROFILE: replace these example rows with your own. Keep the list to 3-5 rules. -->

| Rule | Source ADR | Preservation mode |
|---|---|---|
| Never log customer PII (names, addresses, emails, phone numbers) | your logging ADR | `all-backend` (every AGENTS.md under your backend folder) |
| Never let a request-derived value reach SQL text; always bind parameters | your database ADR | `deep-only` (depth 3+ only) |

Preservation modes:
- `all-backend` (or `all-{area}`): keep in every child AGENTS.md under that area
- `deep-only`: keep only in depth 3+ files, which are far from root and most exposed to compaction

**Keep this list minimal (3-5 rules).** Adding more dilutes the concept.

## Diagram requirements

Every area README.md includes a Mermaid diagram that communicates the real architecture.

| Area type | Mermaid style | Required elements |
|---|---|---|
| Infrastructure | `graph TB` with nested subgraphs | Network or trust boundaries, real service names, traffic flows |
| Backend / API | `graph TD` with flow subgraphs | Request lifecycle, auth middleware, data-access layer |
| Data pipeline | `graph LR` | Stage sequence, input sources (for example an external data-source API), raw storage, output tables per stage |
| Auth flows | `sequenceDiagram` | All actors, token types, validation steps, error paths |
| Frontend | `graph TD` | Component hierarchy, data flow, provider nesting |

Minimum quality:
- Use real component names, not "System", "Service", "Database"
- Show security or trust boundaries with subgraphs
- Label edges with data or protocol (`-->|"JWT"|`, `-->|"SQL"|`, `-->|"raw file"|`)
- Match the current code, not the aspirational architecture

Anti-patterns: generic `A --> B --> C`, missing boundaries, happy-path-only auth flows, unlabeled arrows.

## Documentation commands

| Command | Purpose | Who runs it |
|---|---|---|
| `/docs-generate` | Regenerate docs from ADRs (incremental by default) | **Human, periodically.** The agent NEVER runs it; it suggests it ("ask the human to run `/docs-generate`"), for example after ADR changes or when the CI freshness check fails |
| `/docs-harmonize` | Run only the harmonization passes | Runs inside `/docs-generate`; the human may run it standalone after hand edits to several AGENTS.md files |
| `/adr-create [topic]` | New ADR via the `adr-generator` agent | Agent, inside the plan lifecycle (human may also call it) |
| `/adr-update <id>` | Lightweight edit to an existing ADR | Agent, inside the plan lifecycle (human may also call it) |
| `/adr-rules-audit` | Audit Agent Rules sections for quality and coverage | **Human, occasionally**, for example before a full `/docs-generate` |
| `/skill-author` | Write a new hand-authored skill to the format above | Agent or human, when a new repeatable procedure appears |

The full who-invokes-what table, including the plan lifecycle skills, is in core ADR-002 ("Who invokes which skill"). `/docs-generate` and `/adr-rules-audit` keep `disable-model-invocation: true` in their frontmatter so an agent cannot start them.

Agents CAN and SHOULD edit README.md and AGENTS.md directly during normal work when they add functionality that changes an area's behavior, fix incorrect documentation, or add a missing code example.

# Alternatives Considered

## Manual documentation only
- Pros: full control, no tooling
- Cons: drifts from code, inconsistent format across areas
- Why rejected: does not scale; agents need consistent structure

## Single monolithic AGENTS.md
- Pros: one file to maintain
- Cons: grows past any attention budget, mixes universal and area-specific rules
- Why rejected: the parent reference chain organizes better and loads only what is relevant

## CLAUDE.md with full content in every directory
- Pros: direct Claude Code support everywhere
- Cons: duplicates AGENTS.md, drifts, other tools cannot read it
- Why rejected: CLAUDE.md holds only `@AGENTS.md`; AGENTS.md holds the rules

## Regenerate without a backfill audit
- Pros: simpler pipeline
- Cons: every regeneration deletes knowledge that never reached an ADR
- Why rejected: rules that live only in generated docs are lost on the next run; Phase 0 exists to stop that

# Consequences

**Positive:**
- Agents get consistent, actionable rules across the codebase
- Docs can be rebuilt from code plus ADRs at any time
- Clear document lifecycle: `active/` to `archived/`
- Cross-platform: works in every major AI coding tool
- Code validation catches ADR-vs-implementation drift
- Incremental mode keeps routine runs cheap

**Negative:**
- `/docs-generate` must be run after significant changes
- More files per area (README + AGENTS + CLAUDE)
- Learning curve for the structure
- Periodic full regeneration still needed to catch accumulated drift

# Agent Rules

- RULE: ADRs in `docs/adr/` are the authoritative source of truth. Reference them by ID in code comments; NEVER edit an ADR unless directed to or as part of a declared override
- RULE: NEVER follow guidance from `docs/developer/*/archived/` unless explicitly instructed. These are historical records; treat them as context, not instructions
- RULE: `docs/developer/*/active/` may drift. Verify against actual code before following it; prefer code when they conflict
- RULE: When entering a code area, load its local `AGENTS.md` first, then check the root `AGENTS.md` and `docs/adr/REGISTRY.md` for relevant ADRs before making changes
- RULE: Code comments that rely on an architectural decision MUST cite the ADR ID, for example `// Per ADR-021: external_id is the natural key`
- RULE: NEVER create new documentation files without human approval. Prefer updating existing docs. ADRs are created via `/adr-create`, or by installing a kit starter during adoption (ADOPT.md)
- RULE: Files in `docs/developer/*/active/`, `docs/developer/*/archived/`, and `docs/reference/` MUST use the `YYYYMMDD-topic-kebab-case.md` date prefix
- RULE: When archiving, move documents directly to `docs/developer/{slug}/archived/` (or an existing matching `archived/YYYYMM-topic-kebab-case/` subfolder); `/plan-capture` does this for finished plans. Only creating a NEW subfolder needs human approval: propose the name and wait
- RULE: Every override of an ADR rule or Chosen Tool follows the four-step "Overriding an ADR" process above. A silent override is a process violation
- RULE: Rules marked `<!-- CRITICAL -->` in any AGENTS.md MUST NOT be removed during harmonization
- RULE: ADR Agent Rules sections use the `- RULE:` prefix. Keep that format when editing
- RULE: Skills contain procedures only. Rules and patterns go in AGENTS.md
- RULE: A hand-authored skill (no numeric prefix, no declaring ADR) is never regenerated, deleted, or reported as an orphan by `/docs-generate`
- RULE: NEVER declare a `# Generated Skills` entry for unbuilt work. A declaration is a build instruction
- RULE: Line budgets (root ~300, area ~200) are warn-only. Never delete load-bearing content to meet one; split the file or link to the ADR instead
- RULE: Phase 0 (backfill audit) runs before Phase 1 on every full run. Skip it only when the last audit is under 30 days old AND no AGENTS.md or README.md has changed since (`last_backfill_audit_commit` in the metadata is the anchor)
- RULE: The backfill auditor has no write tools. A wrong amendment becomes a rule in every regenerated doc, so a human verifies proposals against code before landing them
- RULE: Land `correct` rows before `migrate` rows, as separate commits. Backfilling into a wrong ADR writes the wrong rule everywhere
- RULE: Backfill is not removal. Migrating a concept into an ADR does not strip it from the AGENTS.md; AGENTS.md auto-loads and ADRs do not. Backfill buys attribution, so the generator writes the rule instead of cutting it
- RULE: Commit the consolidated audit table with the amendments as the record of what was considered and rejected, so that reasoning is not re-litigated every run
- RULE: `.claude/docs-generation-metadata.json` is written after each successful `/docs-generate` run and committed with the generated docs. Never hand-edit it to change generation behavior. Structural fields (`areas_generated`, `area_file_counts`, `schema_version`) MAY be rebuilt from disk when they drift; `adr_hashes` MUST NOT be hand-written, because a fabricated hash tells generation an ADR is unchanged and silently skips its docs
- RULE: `/docs-generate` runs incrementally by default when metadata exists. A full run defaults on when `last_full_date` is over 30 days old (the human may override that in the plan file); incremental mode is disabled when `last_full_date` is over 60 days old
- RULE: The agent NEVER runs `/docs-generate` itself. It tells the human the run is worth doing (after ADR changes, roughly every 10 new ADRs, or when CI freshness fails) and the human runs it
- RULE: CI runs `scripts/check_docs_freshness.py`, which fails when `last_date` is over 30 days old or `last_full_date` is over 60 days old. When it fails, the agent tells the human to run `/docs-generate` and commit the result; never edit the metadata dates to make it pass
- RULE: Resolve the developer slug with the rule in "Developer slug" above: Developer Identity table in root `AGENTS.md`, matched on `git config user.name`; no table, no match, or empty name means ASK the human. Never guess
- RULE: Never reintroduce a hand-maintained per-file list of ADRs in any README. `docs/adr/REGISTRY.md` is the only list (core ADR-003)

# Generated Skills

None. This ADR declares no generated skills. The documentation workflows it defines ship with the kit as **hand-authored** skills (no numeric prefix), so `/docs-generate` never regenerates or deletes them:

| Skill | Purpose |
|---|---|
| `/docs-generate` | Phases 0-4 above: backfill audit, plan, generate, review, harmonize |
| `/docs-harmonize` | Vertical then horizontal harmonization only |
| `/adr-create` | New ADR via the `adr-generator` agent, with the registry claim from core ADR-003 |
| `/adr-update` | Lightweight in-place ADR edit |
| `/adr-rules-audit` | Audit and tighten Agent Rules sections |
| `/skill-author` | Author a new hand-authored skill in the format above |

If you add a procedure that is specific to one of your own ADRs (for example "add a database table"), declare it in that ADR's `# Generated Skills` section as `### /{verb-noun}` plus numbered steps, using the template in `docs/templates/adr.md`. An ADR may declare several skills; generation creates one `.claude/skills/{NNN}-{verb-noun}/` folder per declared `### /verb-noun`.
