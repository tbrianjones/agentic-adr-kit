---
name: docs-generate
description: Generates workflow Skills, area README.md and AGENTS.md files, and root docs from the ADRs plus codebase analysis, in five phases (ADR backfill audit, plan, generate, review, harmonize), incrementally when metadata exists. Use when user mentions generate docs, regenerate documentation, update AGENTS.md, create skills from ADRs, refresh README, documentation is stale, or sync docs with code.
argument-hint: "[audit | plan | <path>]"
disable-model-invocation: true
---

<!--
ORCHESTRATOR CRITICAL RULES

1. WRITE PERMISSION: writer subagents need Write/Edit on documentation paths; grant a
   narrow allow rule (`**/AGENTS.md`, `**/README.md`, `**/CLAUDE.md`, `.claude/skills/**`)
   or approve the prompts.

2. CONCURRENCY LIMIT: never spawn more than 6 agents in parallel. Work in batches of 6
   and wait for each batch to finish.

3. MODEL SELECTION (recommended):
   - Skill generation: faster model (e.g. sonnet). Templated transformation from one ADR.
   - Area generation: strongest model (e.g. opus). Needs deep code understanding.
   - Planning: strongest model. Architectural analysis.
   - Review: faster model. Pattern matching against rules.
   - Vertical harmonization: faster model. Subtree pattern matching.
   - Horizontal harmonization: strongest model. Cross-repo reasoning.
-->

# Documentation Generation

Generate Skills, `README.md`, and `AGENTS.md` from ADRs and code. Rules, plan paths, and
the developer slug: core ADR-001 (Documentation System).

**Who runs this: the human, periodically** (core ADR-002, "Who invokes which skill"). An
agent never starts it; `disable-model-invocation: true` keeps it that way. Agents suggest a
run after ADR changes or when the CI freshness check fails.

## When to start using this

Once you have **about 10 ADRs and a few distinct code areas**. Before that, the machinery
costs more than it saves: hand-write the root `AGENTS.md` from `docs/templates/AGENTS.root.md`,
add an area `AGENTS.md` by hand (from `docs/templates/AGENTS.area.md`) when an area earns one, and keep rules in ADRs from day one
so this skill has a source to generate from later.

## Architecture

**Plan file as contract:**
0. **Phase 0 first:** backfill auditors compare every doc against the ADRs and propose
   amendments, so generation cannot destroy knowledge that has no ADR home
1. A planner writes a human-readable plan to `docs/developer/{slug}/active/YYYYMMDD-docs-generate-plan.md`
2. The human approves by checking boxes in the plan file
3. Generator agents read from disk and write to disk
4. Minimal data passes between components

`{slug}` (core ADR-001): match `git config user.name` against the Developer Identity table
in root `AGENTS.md`. No table, no match, or an empty name: ASK the human and offer to add the
row. Never guess. Resolve it once here and pass it to every subagent.

## Design principles

1. **ADRs are the source of truth.** Skills and AGENTS.md derive from ADRs. Generation never
   modifies ADRs; **Phase 0 does**, deliberately and under human review, so the source is
   complete before anything derives from it.
2. **Conflict hierarchy:** ADR > code > existing docs. Code may be ahead of the ADRs; make a
   judgment call and flag the discrepancy.
3. **CLAUDE.md mirrors AGENTS.md:** every directory with an `AGENTS.md` gets a `CLAUDE.md`
   containing only `@AGENTS.md`.
4. **Single writer per file:** one agent produces all content for a file.
5. **No redundancy:** the parent reference chain prevents duplication; harmonizers enforce it
   (except Critical Rules, core ADR-001).
6. **Two tracks:** AGENTS.md (for agents) and README.md (for humans), both harmonized.
7. **Line budgets are warn-only:** root AGENTS.md about 300 lines, area AGENTS.md about 200,
   Skills under 500. A budget prompts cleanup; it never justifies deleting content. These
   are attention budgets: instruction-following degrades as files grow, so keep them tight.
8. **Git is the staging area:** files are written directly; review with `git diff`.
9. **Regenerate, don't patch:** output is a fresh synthesis from ADRs + code, with the
   existing docs read as input.
10. **Deep understanding:** agents read the code and the stack's best practices, not just filenames.
11. **Incremental by default:** with metadata present, only stale areas regenerate. The first
    run (no metadata) is always full.
12. **Periodic full runs:** a full run defaults on when `last_full_date` is over 30 days old
    (overridable in the plan file); incremental is disabled when it is over 60 days old.

## Arguments

- Empty: full five-phase workflow (Phase 0 audit → plan → generate → review → harmonize)
- `audit`: Phase 0 only (proposes ADR amendments, writes no docs)
- `plan`: Phase 1 only (writes the plan file and stops)
- `<path>`: generate docs for one area only (skips planning, review, harmonization)

## Never-Generate List

**These files are produced by something else. Generation MUST NOT create, overwrite, or
propose deleting them.** Skip them in every phase.

| Path | Owned by | Why |
|---|---|---|
| *(example)* `docs/api/AGENTS.md` | a codegen script | Generated from code; a test diffs it against fresh output, so hand-writing it breaks CI |
| *(example)* any directory of `*.md` files that code loads as data (prompt files, seed content, fixtures) | the loader | An `AGENTS.md` placed there would be loaded as data along with the real files. Document the **parent** directory instead |

Add a row here (never a marker inside the file) when a doc becomes code-generated: a marker
written into a generated file is erased the next time its generator runs.

## Pre-flight checks

1. **ADRs exist.** If `docs/adr/` is empty, warn: "No ADRs found. Skills require ADRs.
   Proceed with area docs only?"
2. **Clean tree (HARD STOP).** Run `git status`. If dirty, STOP: "Working tree has
   uncommitted changes. Commit first: generation rewrites docs in bulk, and the rollback
   (a `git checkout` of every tracked `AGENTS.md`, `README.md` and `CLAUDE.md`, see Error recovery) would destroy your uncommitted work too."
3. **Branch.** On your integration or release branch, warn and recommend a feature branch.
4. **Incremental metadata.** Check `.claude/docs-generation-metadata.json`:
   - Absent → full run. Tell the user.
   - `last_full_date` over 60 days old → "Incremental disabled, last full run was {N} days ago."
   - `last_full_date` over 30 days old → tell the planner; the plan defaults full-regen on
     (the human may uncheck it in the plan file).

## Phase 0: ADR backfill audit

**Goal:** make the ADRs complete and correct BEFORE anything is regenerated.

**Not optional, never skipped for speed.** Generation rewrites docs from ADRs, so knowledge
that lives only in a doc is deleted, and that is exactly how hard-won incident knowledge
gets lost.

### Skip conditions (the only ones)

Skip Phase 0 only when both hold:
- metadata `last_backfill_audit` is within 30 days, AND
- `git diff --name-only {last_backfill_audit_commit}..HEAD -- AGENTS.md README.md '*AGENTS.md' '*README.md'` is empty

A scoped run (`/docs-generate <path>`) audits only that subtree.

### Spawn auditors

Batch by subtree, max 6 concurrent. One batch per top-level code area, plus one for
`docs/` + `.claude/` + root.

```
subagent_type: "docs-adr-backfill-auditor"   (read-only, strongest model)

Prompt:
"Audit every AGENTS.md and README.md under {subtree} against docs/adr/.
See your agent instructions for the filter, the verdict set, and the table format.
You MUST NOT edit any file."
```

### Consolidate and gate

1. Merge the tables. Report totals: files, blocks, `migrate`, `correct`, `drop`, `leave`.
2. **Sanity-check the rate.** If a batch proposes migrating a large share of one file (for
   example, more than about a quarter of its blocks), the auditor probably misread the
   filter; re-run that batch.
3. **Verify every `migrate` and `correct` row against the code before landing it.** Agents
   propose; a human lands. Audits have proposed confident claims that the code refuted.
4. Land `correct` rows FIRST, as their own commit. They fix ADRs that are actively wrong;
   backfilling into a wrong ADR spreads the wrong rule into every doc.
5. Land `migrate` rows as a second commit.
6. Commit the consolidated table to `docs/developer/{slug}/active/` as the record of what
   was considered and **rejected**, so the next audit does not re-litigate it.
7. Write `last_backfill_audit` and `last_backfill_audit_commit` into the metadata.

**Do not start Phase 1 until the amendments have landed.**

## Phase 1: Plan

Spawn the planner (writes a file, strongest model):

```
subagent_type: "docs-planner"

Prompt:
"Analyze this codebase and create a documentation generation plan.

Write the plan to: docs/developer/{slug}/active/{YYYYMMDD}-docs-generate-plan.md

Incremental context:
- Metadata path: .claude/docs-generation-metadata.json
- Metadata exists: {yes/no}
- Force full: {true if requested, no metadata, or last_full_date over 60 days old}
- Default full (human may uncheck): {true if last_full_date over 30 days old}
- Developer slug: {slug, already resolved per core ADR-001}

See your agent instructions for the plan template and analysis process."
```

Present to the user:

```
Documentation plan created: docs/developer/{slug}/active/{YYYYMMDD}-docs-generate-plan.md

- Mode: {incremental|full} ({reason})
- {N} stale areas to regenerate (of {M})
- {N} fresh areas to skip
- {N} skills to generate
- {N} code-ADR mismatches to review

Either tell me what to include/exclude, or edit the checkboxes and say "continue".
```

**Wait for explicit approval.** Verbal instructions → update the checkboxes, confirm, proceed.
"cancel" → move the plan to `docs/developer/{slug}/archived/` and stop.

## Phase 2: Generate (bounded batching)

**Goal:** predictable context per agent and visible progress.

- Skills: one agent per ADR that declares a workflow in `# Generated Skills`
- Areas: batched by depth, max 5 areas per batch agent
- Root: last
- **Never more than 6 agents in parallel.**

### Order

1. **Skills**
2. **Areas**, deepest first
3. **Root** `AGENTS.md`, `README.md`, `CLAUDE.md`, after every area, so it can point at them

### Progress file

Write `docs/developer/{slug}/active/{YYYYMMDD}-docs-generate-progress.md`:

```markdown
# Generation Progress
Plan: {plan path}  |  Started: {ISO timestamp}

| Kind | Item | Status |
|------|------|--------|
| skill | ADR-021 | pending |
| area | depth 3, batch A | pending |
| root | root | pending |

Status values: pending | running | done | failed | skipped (fresh/unchanged)
```

The file is for visibility, not resume. If anything fails, rerun from scratch.

### Pre-generation cleanup

For each checked item in the plan's **Stale Skills** and **Stale Documentation** sections,
delete it (`rm -rf .claude/skills/{folder}/`, `rm {path}`) and record it in a deletion
manifest for the final output. If a deletion is blocked, list exactly what to delete and ask
the user to do it, then "continue".

### Incremental filtering

- **Skills:** compare each ADR's current hash with `adr_hashes` in the metadata. Unchanged
  hash AND skill folder exists → skip, log `skipped (unchanged)`.
- **Areas:** only areas with plan status `stale` or `new` are batched; `fresh` areas are
  logged as skipped. **Root always regenerates** (it summarizes every area).

### Generate skills (one agent per ADR)

Batches of 6, wait for each. Writes files, faster model.

```
subagent_type: "docs-adr-skill-generator"

Prompt:
"Generate the skills for ADR-{id}.

Task: {\"adr_id\": \"{id}\", \"plan_path\": \"{plan_path}\"}

Read the ADR and generate one SKILL.md folder for each `### /verb-noun` declared in its
# Generated Skills section. See your agent instructions for format and quality."
```

Layout is flat, one folder per declared workflow:

```
.claude/skills/
├── 021-add-database-table/SKILL.md   # from ADR-021's `### /add-database-table`
└── 022-add-frontend-page/SKILL.md    # from ADR-022's `### /add-frontend-page`
```

The ADR declares `### /{verb-noun}` plus numbered steps; the folder is `{NNN}-{verb-noun}`,
with the ADR number added as the prefix. An ADR may declare several skills; generation
creates one folder per declared `### /verb-noun`. ADRs without a
`# Generated Skills` section (including the core ADRs 001-004) get no agent.

### Generate areas (depth-batched, max 5 per agent)

1. Group the plan's areas by depth (e.g. depth 3: `src/pipeline/stages/`; depth 2:
   `src/pipeline/`, `src/api/`; depth 1: `src/`, `app/`, `infra/`).
2. Split each depth into batches of at most 5.
3. Process depths sequentially, deepest first. Within a depth, run batches in parallel (max 6).
   Children must exist before parents reference them.

```
subagent_type: "docs-area-batch-generator"   (writes files, strongest model)

Prompt:
"Generate docs for depth-{N} areas.

Task: {\"areas\": [\"{path}/\", ...], \"depth\": {N}, \"plan_path\": \"{plan_path}\"}

Process each area sequentially and report completion after each.
See your agent instructions for area documentation format."
```

Update the progress file after each batch.

### Generate root (after all areas)

```
subagent_type: "docs-generator"   (writes files, strongest model)

Prompt:
"Generate root documentation (CLAUDE.md, AGENTS.md, README.md).

Task: {\"task\": \"root\", \"plan_path\": \"{plan_path}\"}

Build AGENTS.md from docs/templates/AGENTS.root.md and read the existing root AGENTS.md
first: carry its hand-maintained sections forward verbatim unless an ADR changed them.

See your agent instructions for root documentation format."
```

### Previous runs

If an old progress file exists in `docs/developer/{slug}/active/`, ask: "Found a progress file
from a previous run. Delete and start fresh?" No partial recovery.

## Phase 3: Review

```
subagent_type: "docs-reviewer"   (read-only, faster model)

Prompt:
"Review all generated documentation for quality issues against core ADR-001.

Input: {
  \"plan_path\": \"{plan_path}\",
  \"incremental\": {true|false},
  \"stale_areas\": [...],
  \"stale_skills\": [...],
  \"fresh_areas\": [...]
}

See your agent instructions for validation checks."
```

Present issues grouped HIGH (must fix, e.g. missing Boundaries section, missing `CLAUDE.md`),
MEDIUM (should fix, e.g. a vague rule), and LOW (e.g. an AGENTS.md over its line budget,
which is warn-only), then ask "Auto-fix what can be fixed? [y/n]".

Auto-fix creates missing `CLAUDE.md` files (`@AGENTS.md`). Other issues: the user edits, or
re-runs generation for that area.

## Phase 4: Harmonize (two-pass)

Remove redundancy within subtrees (vertical), then add cross-area dependencies and root
changes (horizontal). Split this way so each agent fits in context. Same procedure as
`/docs-harmonize`, with the plan path and stale areas passed in.

Run `/docs-harmonize` Steps 2-4 (Critical Rules, subtree split, vertical agents in
parallel, then one horizontal agent), with two additions to each agent's input:

- `plan_path`: the approved plan, instead of `null`
- vertical agents also get `stale_areas` for their group. In incremental mode, skip a
  subtree where every area is fresh

**Wait for all vertical agents.** The horizontal pass always runs, even in incremental
mode: cross-area dependencies are the highest risk in an incremental run, and it is a single
cheap pass.

### Summary and decision

```
Harmonization complete (two-pass):
  Vertical: {files} modified, {N} redundancies removed, {N} patterns elevated,
            critical rules preserved {N}/{N}
  Horizontal: {N} root rules added; cross-area deps {added} added, {verified} verified, {stale} stale
  Overall: {X} lines saved ({Y}%), {N} files over budget (warn-only)

Approve? [y/n] (or `git diff` to review)
```

Approve → finalize. Reject → `git checkout -- <paths>`.

## Finalize

### Platform files (write directly, no subagent)

1. `CLAUDE.md` containing `@AGENTS.md` in every documented area.
2. Optional, if your team also uses Gemini CLI: `.gemini/settings.json` with
   `{"context": {"fileName": ["AGENTS.md"]}}`.
3. `.claude/README.md`, **if present** (do not create one unasked): an index of what actually
   exists under `.claude/` (skills and agents; hooks or settings only if the repo has them),
   one table per kind, each row a link plus a one-sentence summary written fresh (not copied
   frontmatter), footer `Generated: {YYYY-MM-DD} via /docs-generate`.

### Generation metadata

Write `.claude/docs-generation-metadata.json` and **commit it with the generated docs**; it is
the anchor for the next incremental run.

```json
{
  "schema_version": 1,
  "last_commit": "{git rev-parse HEAD}",
  "last_backfill_audit": "{YYYY-MM-DD of the last Phase 0}",
  "last_backfill_audit_commit": "{HEAD at that audit}",
  "last_date": "{YYYY-MM-DD}",
  "mode": "{full|incremental}",
  "last_full_date": "{today on a full run; carried forward on incremental}",
  "areas_generated": ["{areas regenerated this run}"],
  "adr_hashes": { "{adr_id}": "{md5 of the ADR file}" },
  "adr_to_area_mapping": { "{adr_id}": ["{areas where its patterns appear}"] },
  "area_file_counts": { "{area}": "{count of code files, excluding tests and config}" }
}
```

- `adr_hashes`: `md5 -q {file}` (macOS) or `md5sum {file}` (Linux), computed from disk.
  **Never hand-write a hash**: a fabricated hash tells the next run an ADR is unchanged and
  silently skips regenerating its docs.
- `adr_to_area_mapping`: copy from the plan's Change Detection section.
- `schema_version`: the metadata format version (start at 1). Bump it only when the shape of
  this file changes, so `scripts/check_docs_freshness.py` and the planner can tell formats apart.
- Structural fields (`areas_generated`, `area_file_counts`, `schema_version`) may be rebuilt
  from disk if they drift. Do not hand-edit the file to change generation behavior.

### Archive

```bash
mv docs/developer/{slug}/active/{YYYYMMDD}-docs-generate-plan.md     docs/developer/{slug}/archived/
mv docs/developer/{slug}/active/{YYYYMMDD}-docs-generate-progress.md docs/developer/{slug}/archived/
```

### Final output

Show the full manifest: mode (and, if incremental, regenerated vs skipped counts for areas
and skills); every skill, area, and root file written; skill folders and doc files deleted
(with reasons); fresh areas skipped; harmonization totals. End with: "Run `git diff` to
review all changes before committing." Track files as they are written so the list is exact.

## Incremental mode at a glance

| Item | Regenerated when |
|---|---|
| Skill | its ADR hash changed, or its folder is missing |
| Area | the planner marks it `stale` (code changed, or an ADR mapped to it changed) or `new` |
| Root | always |
| Vertical harmonizer | its subtree has at least one stale area |
| Horizontal harmonizer | always |

Force a full run with the plan's full-regen checkbox. Full runs default on when
`last_full_date` is over 30 days old and are mandatory when it is over 60.
A typical three-area change runs roughly a third of the agents of a full run.

## Scoped runs

- `/docs-generate plan`: writes the plan file and stops; run the full workflow later.
- `/docs-generate <path>`: one `docs-area-batch-generator` with a single-item batch and
  `plan_path: null`. Skips planning, review, and harmonization. Good for iterating on one area.

## Error recovery

- **Generation failed:** read the progress file to see what completed, review with
  `git status` / `git diff`, delete the progress file, rerun from scratch.
- **Start over:**
  ```bash
  # ls-files lists only tracked files that exist, so a missing README.md or CLAUDE.md cannot abort the rollback.
  # The :(glob) form matches the root file as well as every nested one.
  git ls-files -z -- ':(glob)**/AGENTS.md' ':(glob)**/README.md' ':(glob)**/CLAUDE.md' '.claude/skills/' | xargs -0 git checkout --
  rm docs/developer/{slug}/active/*-docs-generate-progress.md
  ```
- **Corrupt plan file:** delete it and run `/docs-generate plan`.
- **Subagent timeout:** retry once, then report the failure and continue with the others.

## Edge cases and subagent questions

- No ADRs: warn, area docs only, no skills. Area with no code files: skip with a warning.
- Line budget exceeded: generate anyway, report as LOW in review.
- ADR and code disagree: ADR > code > docs, flag it. Docs contradict both: regenerate from ADR + code.
- Plan has nothing checked: ask the user to check boxes first.
- Sibling areas have conflicting rules: the harmonizer elevates to the parent with a note.
- Subagent questions: answer directly about structure, which ADRs apply, what the code shows,
  or how to read the plan. Escalate to the user only for subjective choices, domain knowledge
  not in the repo, or destructive-action confirmation.

## Agent spawning summary

Per phase: 0 backfill auditors (read-only, one per subtree); 1 planner (single); 2 skill
generators (one per ADR with skills), area batch generators (max 5 areas each, deepest
first), root generator (single, last); 3 reviewer (read-only); 4 vertical harmonizers
(parallel) then one horizontal. Never more than 6 at once. Why: one ADR per skill agent
keeps context focused, 5 areas per batch keeps it predictable, and deepest-first means
children exist before parents reference them.

## Context to gather at start

```bash
ls -la
find . \( -name README.md -o -name AGENTS.md -o -name CLAUDE.md \) -not -path "*/node_modules/*" -not -path "*/.next/*" | head -50
ls docs/adr/*/*.md 2>/dev/null || echo "No ADRs yet"
ls .claude/skills/ 2>/dev/null || echo "No skills yet"
cat .claude/docs-generation-metadata.json 2>/dev/null || echo "No metadata"
```
