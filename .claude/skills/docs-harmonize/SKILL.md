---
name: docs-harmonize
description: Removes redundant content from AGENTS.md and README.md files with a two-pass pipeline, parallel vertical subtree harmonizers followed by one horizontal cross-area harmonizer, while preserving Critical Rules. Use when user mentions harmonize docs, dedupe AGENTS.md, redundant rules, docs cleanup, or AGENTS.md files have accumulated duplicate rules between /docs-generate runs.
---

# Harmonize Documentation

Standalone redundancy cleanup for `AGENTS.md` and `README.md` files. This is the same
Phase 4 that `/docs-generate` runs, without regenerating anything. It normally runs inside
`/docs-generate`; the human may also run it on its own (core ADR-002, "Who invokes which skill").

## When to use

- Between `/docs-generate` runs, when agents have added redundant rules during normal work
- After manual edits to several `AGENTS.md` files
- When the same rule shows up in a parent and a child `AGENTS.md`

## Pre-flight: clean tree (HARD STOP)

Run `git status --porcelain -- AGENTS.md README.md '*AGENTS.md' '*README.md'`. If it lists any file, STOP:
"Uncommitted changes in AGENTS.md or README.md files. Commit or set them aside first:
harmonization edits these files in bulk, and the rollback
(`git ls-files -z -- ':(glob)**/AGENTS.md' ':(glob)**/README.md' | xargs -0 git checkout --`) would destroy your uncommitted work too."
Do not start Step 1 until the command prints nothing.

## Process

### Step 1: Discover documentation files

```bash
find . -name "AGENTS.md" -not -path "*/node_modules/*" -not -path "*/.next/*" -not -path "*/dist/*" | sort
find . -name "README.md" -not -path "*/node_modules/*" -not -path "*/.next/*" -not -path "*/dist/*" | sort
```

Report: `Found {N} AGENTS.md files and {N} README.md files.`

Skip every path on the **Never-Generate List** in `/docs-generate` (generated files and
directories whose `*.md` files are data read by code).

### Step 2: Read the Critical Rules registry

Read the Critical Rules table in core ADR-001 (Documentation System; default path
`docs/adr/dev-process/001-documentation-system.md`, check `docs/adr/REGISTRY.md` if your
install remapped it). These rules are **intentionally repeated** in child `AGENTS.md`
files so they survive context compaction in long sessions, and must NOT be removed.
In the files themselves they are marked `<!-- CRITICAL -->`.

Show the user what will be preserved, for example:

```
Critical Rules (preserved during harmonization):
  1. Never let a request-derived value reach SQL text (deep-only: depth 3+)
  2. Never log customer PII (all-backend: every backend child)
```

If the table is empty, say so and continue; nothing is exempt.

### Step 3: Plan the subtree split

Group the repo's top-level documented directories into **2 to 4 subtrees** of similar size,
so each vertical agent fits its subtree and the ADRs it references into context. Typical:

| Group | Example subtrees |
|-------|------------------|
| Backend | `server/` or `backend/` or `src/api/` |
| Frontend | `app/`, `components/`, `lib/` |
| Infrastructure + rest | `infra/`, `scripts/`, `docs/` |

A small repo can use a single vertical agent.

### Step 4a: Spawn vertical harmonizers (parallel)

One `docs-vertical-harmonizer` per group, all in one message. Writer subagents need
Write/Edit on documentation paths; grant a narrow allow rule (`**/AGENTS.md`, `**/README.md`,
`**/CLAUDE.md`, `.claude/skills/**`) or approve the prompts.
Recommended model: a faster model (e.g. sonnet); this is subtree pattern matching.

```
subagent_type: "docs-vertical-harmonizer"

Prompt:
"Harmonize documentation within the {group} subtree(s).

Input: {\"subtrees\": [\"{dir}/\", ...], \"root_agents_path\": \"AGENTS.md\", \"plan_path\": null}

See your agent instructions for harmonization rules."
```

**Wait for all vertical agents to complete.**

### Step 4b: Spawn the horizontal harmonizer (sequential)

Collect every vertical result and spawn one `docs-horizontal-harmonizer`. Recommended model:
the strongest available (e.g. opus); this is cross-repo reasoning.

```
subagent_type: "docs-horizontal-harmonizer"

Prompt:
"Process cross-area dependencies and root-level changes.

Input: {\"vertical_results\": [{vertical_1_output}, {vertical_2_output}, ...], \"plan_path\": null}

See your agent instructions for cross-area dependency discovery and root editing rules."
```

### Step 5: Report results

```
Harmonization complete (two-pass):

Vertical pass (per subtree):
  {group 1}: {X} redundancies removed, {Y} patterns elevated
  {group 2}: {X} redundancies removed, {Y} patterns elevated

Horizontal pass:
  Root rules added: {N}
  Cross-area deps: {added} added, {verified} verified, {stale} stale

Overall:
  Context savings: {X} lines removed ({Y}% reduction)
  Files over the line budget: {N}  (warn-only)
  Critical rules preserved: {N}/{N}

Run `git diff` to review changes before committing.
```

## Rules

- Harmonization removes **duplication**, never **knowledge**. If a block exists only in one
  doc and has no ADR home, it stays; list it in the report as a backfill candidate and tell
  the human a `/docs-generate audit` run (theirs to start) would propose the ADR amendment.
- Line budgets are warn-only (core ADR-001). A budget never justifies deleting content.
- Never edit an ADR from this skill.
- Never start with uncommitted `AGENTS.md` or `README.md` changes (Pre-flight). That is what keeps `git ls-files -z -- ':(glob)**/AGENTS.md' ':(glob)**/README.md' | xargs -0 git checkout --` a safe rollback (it restores the root files and every nested one, and skips any that do not exist).
