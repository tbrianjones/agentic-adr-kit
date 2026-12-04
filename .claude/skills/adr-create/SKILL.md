---
name: adr-create
description: Creates a new Architecture Decision Record in MADR format, with decision drivers, alternatives, and Agent Rules that flow into generated documentation. Spawns the adr-generator agent, which claims the ADR number from docs/adr/REGISTRY.md. Use when user mentions create ADR, new ADR, document decision, record architecture choice, why did we choose, capture rationale, or architectural decision.
argument-hint: "[topic]"
---

# Create ADR

Spawn the `adr-generator` agent (`.claude/agents/adr-generator.md`) to create a new ADR.

Topic context: $ARGUMENTS

Pass the agent: the topic, a 2-3 sentence summary of the conversation that led here
(the decision, the options discussed, the constraints), and any file paths already
identified. The agent verifies claims against the code, asks clarifying questions,
claims a number, and writes the file. Do not draft the ADR yourself.

## Decision triggers (quick reference)

Create an ADR when the decision:
- Affects more than one person or more than one area of the code
- Has long-term consequences or real trade-offs
- Is architecturally significant (not an implementation detail)
- Has security, privacy, or data-correctness implications
- Would be hard or expensive to reverse

**If someone has asked "why?" twice about this decision, write an ADR.**

Do not write an ADR for: a bug fix, a one-off refactor, a style preference already covered
by a linter, or a choice that is trivially reversible.

## Number allocation (non-negotiable)

The number is claimed from `docs/adr/REGISTRY.md`, **never** by listing `docs/adr/`.
Core ADR-003 (ADR Numbering and Registry) owns these rules; the short version:

1. Read `docs/adr/REGISTRY.md`. It lists every taken number, every `RESERVED` number,
   and the lowest available number.
2. Cross-check numbers claimed on unmerged remote branches:
   ```bash
   git fetch origin --quiet
   for b in $(git branch -r --format='%(refname:short)' | grep -v HEAD); do
     git ls-tree -r --name-only "$b" -- docs/adr
   done | grep -oE '/[0-9]{3}-' | tr -d '/-' | sort -u
   ```
3. Take the lowest number that is in neither list and is not `RESERVED`.
4. Add the registry row **in the same commit** that creates the ADR. A number is claimed
   when the registry row lands, not when the file does.
5. For speculative or multi-week work, mark the row `RESERVED` with the branch name.
6. Run `python3 scripts/check_adr_numbering.py` before handing back.

Why: globbing the working tree only sees the current branch. Developers on parallel
branches each see the same "highest" number and each claim the next one, and a collision
found late is expensive to untangle once the number is widely cited.

## What the agent produces

- File: `docs/adr/{domain}/NNN-kebab-title.md` (three-digit, zero-padded), written from
  `docs/templates/adr.md`
- Status `Proposed` until the human accepts it (`Accepted` when the human approves it in
  the same session)
- MADR shape: frontmatter (`id`, `title`, `status`, `date`, `tags`, optional `supersedes`),
  Context, Decision Drivers, Decision, Alternatives Considered, Consequences,
  Agent Rules (`- RULE:` lines), optional `# Generated Skills` (declared as
  `### /{verb-noun}` plus numbered steps; generation later builds `{NNN}-{verb-noun}/`)
- A new row in `docs/adr/REGISTRY.md`

## After the ADR lands

- Do NOT run `/docs-generate` (it is human-run, core ADR-002). If the ADR has Agent Rules
  that change how an area is worked on, either add the rule to that area's `AGENTS.md` by
  hand now, or tell the human: "ADR-NNN changes rules for `{area}`; worth running
  `/docs-generate` (or `/docs-generate {area}`) when convenient." Once the repo has about
  10 ADRs, also remind the human that periodic `/docs-generate` runs keep AGENTS.md in sync.
- If the ADR declares a `# Generated Skills` workflow, the next `/docs-generate` run builds
  it; tell the human, or write it now with `/skill-author`.
- If it supersedes an older ADR, run `/adr-update <old-id>` to mark the old one
  `Superseded` and point at the new one.

## Related skills

- `/adr-update <id>`: update, supersede, or deprecate an existing ADR
- `/adr-rules-audit`: audit Agent Rules quality across all ADRs
- `/adr-audit`: check a branch against the ADRs that apply to it
