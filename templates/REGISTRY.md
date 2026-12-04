# ADR Number Registry

**This file is the single source of truth for which ADR numbers are taken.** The
folder tree is not. Rules: core ADR-003, ADR Numbering and Registry (default path
`docs/adr/dev-process/003-adr-numbering-and-registry.md`; if your install remapped the core
ADRs, its row below gives the folder).

Enforced by `scripts/check_adr_numbering.py`, which runs on every PR (see
`.github/workflows/` for the ADR numbering job). It fails when a file has no row,
a row has no file (unless `RESERVED`), a file takes a `RESERVED` number, two files
share a number, or the folder column below disagrees with the file's folder.

## How to claim a number

1. **Read this table**, not `ls docs/adr/`. Your branch cannot see what other
   branches have claimed. With several long-lived branches, also run
   `git log --all --diff-filter=A --name-only -- 'docs/adr/*/*.md'`.
2. Take the **lowest number in Available** below.
3. **Add the row to the Registry table in the same commit that creates the ADR.**
   A number is claimed when the registry row lands, not when the file does.
4. If the work is speculative or spans weeks, add the row now with status
   `RESERVED (your-branch-name)`. CI fails if anyone else takes it.
5. Update the Available line.
6. Run `python3 scripts/check_adr_numbering.py` before you push.

**Never renumber a merged ADR without counting inbound references first.** The
side with fewer references moves (blast radius beats seniority). Record every
renumber in the ADR's frontmatter (`renumbered_from`, `renumbered_on`), in a
`# Renumbered YYYY-MM-DD` section in its body, and in Collision history below.

## Status of the number space

- **Taken:** 001-004
- **Reserved:** none
- **Available:** 005 and up

## Registry

<!-- One row per ADR or reservation. Columns: # | Folder | Title | Status.
     Folder is the subfolder under docs/adr/. Status: Proposed, Accepted,
     Deprecated, Superseded (by NNN), or RESERVED (branch or reason).
     Keep rows in number order. Do not put other 3-digit table rows in this file. -->

| # | Folder | Title | Status |
|---|---|---|---|
| 001 | dev-process | Documentation System | Accepted |
| 002 | dev-process | Agent Development Protocol | Accepted |
| 003 | dev-process | ADR Numbering and Registry | Accepted |
| 004 | dev-process | Plan Lifecycle | Accepted |

## Collision history

<!-- Add a row whenever a collision is found and resolved. First column names the
     number and both titles, for example "012 (Payout File Storage vs Reminder Scheduling)". -->

| Collision | Resolution | Date | Note |
|---|---|---|---|
