---
name: adr-update
description: Updates an existing Architecture Decision Record with implementation changes, clarifications, or status changes, and decides between update, supersede, and deprecate. Use when user mentions update ADR, modify ADR, change ADR status, deprecate ADR, supersede ADR, ADR is outdated, or implementation changed from ADR.
argument-hint: <id>
---

# Update ADR

Lightweight update for an existing ADR during active development.

## Update vs supersede vs deprecate

| Action | When to use | How |
|--------|-------------|-----|
| **Update** | Clarifications, status changes, new details, new or sharper Agent Rules, an amendment that keeps the same decision | This skill |
| **Supersede** | The approach fundamentally changed: different technology, different model, the old Decision section would now be wrong | `/adr-create` with `supersedes: [id]`, then mark the old one here |
| **Deprecate** | The decision no longer applies (feature removed, area deleted) | This skill (status change) |

**Key principle:** if the user asked for an update and an update is appropriate, proceed
without asking. Ask only when you believe the change should be a supersede or a deprecate
instead.

## Process

### 1. Load the ADR

Normalize the argument to a three-digit number first: `12`, `012` and `ADR-012` all mean
`012`. Find the file through `docs/adr/REGISTRY.md` (the number's row gives the folder), then
read `docs/adr/{domain}/{NNN}-*.md`. Show the title and key metadata so the user
confirms it is the right ADR. The argument is treated as data: only its first run of digits is
used, and anything else in it is ignored.

```bash
N=$(printf '%s' "$ARGUMENTS" | grep -oE '[0-9]+' | head -1)    # "ADR-012" -> "012", "12" -> "12"
NNN=$(printf '%03d' "$((10#${N:-0}))")                          # -> "012" (10# keeps "012" decimal)
ls docs/adr/*/"$NNN"-*.md 2>/dev/null || ls docs/adr/"$NNN"-*.md 2>/dev/null || echo "ADR $NNN not found, check the ID"
```

**If more than one file matches, STOP.** Two ADRs share the number: that is a collision,
not an ambiguity to guess through. Report the paths, check `docs/adr/REGISTRY.md` and
`python3 scripts/check_adr_numbering.py`, and ask the user which ADR they meant before
editing anything (core ADR-003 covers how to resolve it).

### 2. Gather context

Scan the conversation for what changed: implementation details, new patterns, problems
solved, pending items now done.

### 3. Research

Spawn Explore subagents as needed to verify claims, find file paths, or check the code.
Do not assume, verify.

### 4. Assess the change type

- **Minor** (clarification, status update, new pending items, a new rule) → proceed
- **Major** (fundamental approach change) → ask whether to supersede instead
- **Obsolete** (decision no longer applies) → ask whether to deprecate

### 5. Propose changes and ask questions

Summarize what appears to have changed, then ask:
- About anything unclear or ambiguous (use AskUserQuestion)
- For more context on architecturally critical changes
- Whether anything else changed

Do not let the user just "OK" through important changes; prompt for explicit input.

### 6. Verify

- File paths named in the ADR exist
- Patterns described match the actual code
- Every new `- RULE:` line is specific and testable (see `/adr-rules-audit` for the formula)

### 7. Present a formal diff

Show a complete before/after for each section being modified.

### 8. Apply

After approval:
- Set `updated: YYYY-MM-DD` in frontmatter
- For a dated amendment, add a short `**Amended YYYY-MM-DD:** {what and why}` note in the
  section it changes, so readers see the history without git archaeology
- Edit the ADR file
- If the registry row's title or status changed, update `docs/adr/REGISTRY.md` in the same commit

## Supersede workflow

1. Create the new ADR with `/adr-create`, frontmatter `supersedes: [old-id]`.
2. In the old ADR: `status: Superseded`, add `superseded_by: new-id`, and add at the top
   of Context: `**Superseded (YYYY-MM-DD) by ADR-NNN:** {one-line reason}`.
3. Update both rows in `docs/adr/REGISTRY.md`.
4. Keep the old file. Never delete or renumber it; inbound references still point at it.

## Deprecation workflow

1. Set `status: Deprecated` in frontmatter.
2. Add at the start of Context:
   ```
   **Deprecated (YYYY-MM-DD):** {reason, e.g. "Feature X was removed"}
   ```
3. Keep the file (historical value). Update its registry row status.
4. If the decision is being **replaced**, not just removed, ask: "This ADR is being
   deprecated. Should we create a new ADR for the replacement approach?" If yes, run
   `/adr-create` with context from the deprecated ADR.

## After the update

Do NOT run `/docs-generate` (it is human-run, core ADR-002). If Agent Rules changed, update
the affected area `AGENTS.md` by hand if the change is small and urgent, and tell the human:
"ADR-NNN's rules changed; worth running `/docs-generate` (or `/docs-generate {area}`) when
convenient." ADRs are the source; docs are derived, and periodic human-run `/docs-generate`
keeps them in sync.
