---
id: 003
title: ADR Numbering and Registry
status: Accepted
date: 2026-11-09
tags: [adr, numbering, registry, ci, governance]
impact: medium
supersedes: []
depends_on: [001]
---

# Context

ADRs are cited everywhere by number: code comments (`// Per ADR-021`), AGENTS.md rules, plans, skills, commit messages. Almost all of those citations are bare `ADR-0XX` tokens with no folder or title attached. If two documents share a number, every one of those citations becomes ambiguous, and nothing in the citation tells you which one was meant.

**Why a registry.** If the next number is picked by listing the local branch's `docs/adr/` folder, developers on parallel branches each see the same highest number and each take the next one. The collision stays invisible until both ADRs have inbound references, and fixing it means renumbering every citation by hand, reading each one for meaning. Reservations written in prose ("the next number is reserved for a feature branch") are not seen, and hand-maintained per-file ADR lists go stale and hide the collisions further.

# Decision Drivers

- A number must be claimable without seeing other branches
- Reservations must live somewhere greppable and CI-enforced, not in prose
- The registry must be impossible to forget: CI fails if it disagrees with disk
- Renumbers must stay traceable from old citations
- When a collision does happen, the cheaper side must move, not the later arrival

# Decision

**`docs/adr/REGISTRY.md` is the single source of truth for which ADR numbers are taken.** The folder tree is not.

## One number, three places

Every ADR owns exactly one three-digit number, and it appears in three places that must agree:

1. The **filename prefix**: `docs/adr/{domain}/NNN-kebab-title.md`
2. The **`id:` frontmatter field**: `id: 042` (three digits, as a string-comparable key; `id: 42` is a different key to tooling that does raw lookups)
3. Its **row in `docs/adr/REGISTRY.md`**: `| 042 | domain | Title | Status |`

The registry's folder column must match the folder the file actually lives in.

## How to claim a number

1. **Read `REGISTRY.md`**, never `ls docs/adr/`. Your branch cannot see what other branches have claimed.
2. Take the **lowest number listed as Available**.
3. **Add the row in the same commit that creates the ADR.** A number is claimed when the registry row lands, not when the file does.
4. If the work is speculative or spans weeks, add the row with status `RESERVED (branch-name)` now. CI fails if anyone else takes it.
5. With several long-lived branches, also check what other branches have added before taking a number:
   `git log --all --diff-filter=A --name-only -- 'docs/adr/*/*.md'`
6. Run `python3 scripts/check_adr_numbering.py` before pushing.

## Reservations

A reservation is a registry row whose status starts with `RESERVED`. It is the only valid form of reservation. A sentence in an ADR body, a plan, or a PR description reserves nothing. Reasons to reserve:

- An ADR is being written on a long-lived branch
- A number was cited before the ADR existed, and those citations are live (it stays reserved so the citations keep meaning one thing)

Retire a reservation by replacing the row with the real ADR row (same commit as the file) or by deleting it once nothing cites the number.

## When a collision happens: who moves

**Blast radius decides, not arrival order.** The document with more inbound references keeps the number, because every moved reference is a chance to point at the wrong document. Count references first (`grep -rn "ADR-0XX"` over your docs and code folders). Only when counts are comparable, fall back to seniority (first merged keeps it).

"First to the integration branch keeps the number" sounds fair but can move the more-cited ADR. Before moving either side, also check that the target number is free in the registry, so a renumber never lands in an occupied slot.

## How to record a renumber

Record it in three places so the old number stays traceable:

1. **Frontmatter:** `renumbered_from: 0XX` and `renumbered_on: YYYY-MM-DD`. A bare `ADR-0XX` in an old document can then be resolved by grepping for it.
2. **A `# Renumbered YYYY-MM-DD: ADR-0XX to ADR-0YY` section** at the top of the ADR body explaining why this side moved.
3. **A row in the Collision history table** at the bottom of `REGISTRY.md`.

Then sweep inbound references **by meaning, not by pattern.** A bare `ADR-0XX` carries no context, and files that cite both colliding ADRs at once are common. Edit those by hand and re-read them afterward. A renumber's own provenance note keeps the old number on purpose; do not "fix" it.

## CI enforcement

`scripts/check_adr_numbering.py` (dependency-free Python 3) runs on every PR as its own job. It fails when:

- an `.md` file in `docs/adr/` (other than `README.md` and `REGISTRY.md`) is not named `NNN-slug.md`
- an ADR has no YAML frontmatter, or frontmatter without `id:`
- the frontmatter `status:` is missing or is not one of `Proposed`, `Accepted`, `Deprecated`, `Superseded` (a kit starter's `Starter` status fails with its own message)
- the frontmatter `id` does not match the filename prefix, or is not written with three digits
- two ADRs claim the same number
- an ADR exists on disk with no registry row
- a registry row (not `RESERVED`) has no file on disk
- an ADR claims a number the registry marks `RESERVED`
- the registry's folder column disagrees with the file's folder

The job is **not** gated behind a docs-skipping change filter. Many CI setups skip jobs when only `docs/**` or `*.md` changed; a PR that adds only a colliding ADR changes nothing else, so a docs-gated check would never fire on the exact case it exists to catch. The snippet is in `scripts/ci-adr-numbering.yml`.

## No hand-maintained per-file lists

`docs/adr/README.md` may describe the domain folders (one row per folder with its scope). It must not list ADR files. A per-file list maintained by hand will always drift; the registry is the only list, and CI keeps it honest.

# Alternatives Considered

## Allocate by listing the folder
- Pros: zero process
- Cons: each branch sees only its own tree; parallel branches collide
- Why rejected: parallel branches collide, and nothing detects it

## Dates or random IDs instead of sequential numbers
- Pros: no collisions by construction
- Cons: hard to cite and remember, breaks the familiar `ADR-0XX` convention, loses ordering
- Why rejected: a registry plus CI gives collision safety and keeps short, readable citations

## Reservations in prose
- Pros: no file to maintain
- Cons: invisible and unenforced
- Why rejected: nobody reads a reservation buried in an unrelated document

## Central number server or bot
- Pros: atomic claims
- Cons: infrastructure for a problem a text file and a CI job solve
- Why rejected: over-engineered

# Consequences

**Positive:**
- Collisions fail CI before merge instead of surfacing months later
- Reservations are visible to anyone who reads one file
- Old citations stay resolvable after a renumber
- `REGISTRY.md` doubles as the index of all ADRs, with status

**Negative:**
- Two branches that claim the same number still conflict, but now at merge time in `REGISTRY.md`, where it is cheap to fix (the second one takes the next number)
- One more file to edit with every new ADR

# Agent Rules

- RULE: `docs/adr/REGISTRY.md` is the canonical list of ADR numbers. Claim a number by reading it, taking the lowest Available, and adding the row in the same commit as the ADR
- RULE: NEVER allocate an ADR number by listing `docs/adr/`. Your branch cannot see numbers claimed on other branches
- RULE: Filename prefix, frontmatter `id:` (three digits), and registry row MUST agree, and the registry folder column MUST match the file's folder
- RULE: A reservation exists only as a registry row with status `RESERVED (...)`. Never reserve a number in prose
- RULE: Never take a `RESERVED` number that is not yours
- RULE: ADR frontmatter `status:` is one of Proposed, Accepted, Deprecated, Superseded (registry rows may also be `RESERVED`). `Starter` exists only inside the kit's `starter-adrs/` folder and never reaches `docs/adr/`
- RULE: Before renumbering a merged ADR, count inbound references for both sides. The side with fewer references moves
- RULE: Record every renumber in frontmatter (`renumbered_from`, `renumbered_on`), in a `# Renumbered` section, and in the registry's Collision history table
- RULE: Sweep inbound references by meaning, not by find-and-replace. Re-read files that cite both colliding ADRs
- RULE: Run `python3 scripts/check_adr_numbering.py` before pushing any change under `docs/adr/`
- RULE: The ADR numbering CI job MUST NOT be skipped for docs-only changes
- RULE: Never add a hand-maintained per-file ADR list to any README

# Generated Skills

None. This ADR declares no generated skills. The claim procedure above is executed by the kit's hand-authored `/adr-create` skill (and the `adr-generator` agent it spawns), which reads `REGISTRY.md`, takes the lowest Available number, and writes the registry row with the ADR.
