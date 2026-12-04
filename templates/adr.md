---
id: NNN
title: Short Noun Phrase Title
status: Proposed
date: YYYY-MM-DD
tags: [domain, topic]
impact: medium
supersedes: []
depends_on: []
---
<!--
ADR TEMPLATE (MADR + Agent Rules + Generated Skills)
Installed at docs/templates/adr.md. adr-generator (via /adr-create) writes every new ADR from it.

Before you write anything:
1. Claim the number in docs/adr/REGISTRY.md (core ADR-003): take the lowest Available,
   add the row in the SAME commit as this file. Never pick a number by listing docs/adr/.
2. Save as docs/adr/{domain}/NNN-kebab-title.md. `id:` above is the same three digits
   as the filename prefix (write 042, never 42).
3. status: Proposed | Accepted | Deprecated | Superseded (by NNN). No other value passes CI
   (a kit starter's `Starter` status must be changed to Proposed before it lands here).
   A new ADR stays Proposed until the human accepts it (Accepted may be set in the
   same session when the human approves it).
4. impact: low | medium | high (how much code and how many agents this governs).
5. Delete every guidance comment before merging.

Run `python3 scripts/check_adr_numbering.py` before pushing.
-->

# Context

<!--
What forces are at play? What problem, incident, or constraint forced a decision?
Write for someone who was not in the room. Include the story if there was one
("reminders stopped sending for two clinics because ..."). Facts, not opinions.
Two to five short paragraphs.
-->

# Decision Drivers

<!--
The requirements and constraints that decide between options. Bullets.
Each driver should be something an alternative can fail.
-->

- {driver}
- {driver}

# Decision

<!--
What we are doing, stated plainly in the first sentence. Then the detail:
patterns, file locations, data shapes, examples. Prefer tables and code over prose.
If the decision has a procedure (a repeatable multi-step workflow), describe it here
and declare it under Generated Skills below.
-->

{One-sentence decision.}

## {Detail subsection}

# Alternatives Considered

<!-- At least two real alternatives, each with the same three lines. -->

## {Alternative A}
- Pros:
- Cons:
- Why rejected:

## {Alternative B}
- Pros:
- Cons:
- Why rejected:

# Consequences

<!-- What becomes easier, and what becomes harder. Be honest about the negatives. -->

**Positive:**
- {consequence}

**Negative:**
- {consequence}

# Agent Rules

<!--
The most important section. Agents see code (what) but not constraints (why).
/docs-generate copies these into AGENTS.md files, so each rule must stand alone.

How to write a good rule:
- Start with `- RULE:` exactly.
- One constraint per line, imperative, testable: "NEVER x", "MUST y", "Use z for w".
- Name the concrete thing (file, function, table, library), not a vague principle.
- Add the reason after a period or colon when it is not obvious.
- If it is security-critical and must survive context compaction, add it to the
  Critical Rules table in core ADR-001 (keep that table to 3-5 rules total).

Good:  - RULE: Store the raw source file before transforming it. Transformed tables are rebuilt from raw files
Bad:   - RULE: Be careful with data
-->

- RULE: {constraint}
- RULE: {constraint}

# Generated Skills

<!--
OPTIONAL. Delete this section if the decision has no repeatable procedure
(most ADRs have none; their rules flow to AGENTS.md instead).

A declaration here is a BUILD INSTRUCTION. An ADR may declare several skills; generation
creates one folder per declared `### /verb-noun`. Never declare a skill for work that is
not built yet.
Declaration format: a `### /{verb-noun}` heading (no number), then numbered steps.
Generation names the folder {NNN}-{verb-noun}, adding this ADR's number as the prefix:
`### /add-database-table` in ADR-021 becomes .claude/skills/021-add-database-table/.
The core ADRs (001-004) declare none.
Description formula: "{What it does}. Use when user mentions {keywords}."
-->

### /{verb-noun}

**Workflow:** {one line}

```yaml
---
name: {NNN}-{verb-noun}
description: |
  {What the workflow does, third person}.
  Use when user mentions {keyword}, {keyword}, {keyword}.
---
```

**Steps:**
1. {step}
2. {step}

**Verification:** {how to know it worked}
