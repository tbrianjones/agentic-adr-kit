---
name: adr-rules-audit
description: Comprehensive audit and upgrade of the Agent Rules across all ADRs. Produces a plan file for human review before any change, then executes the approved plan with --execute. Keeps rules actionable, specific, non-duplicative, and preventive. Use when user mentions audit rules, improve rules, consolidate rules, update agent rules, rules audit, or rules need improvement.
argument-hint: "[--execute]"
disable-model-invocation: true
---

# ADR Agent Rules Audit

Audit and upgrade the `- RULE:` lines in every ADR. Produces a plan file for review
before executing changes.

## Arguments

- Empty: generate the full audit plan and present it for approval
- `--execute`: execute a previously approved plan (after the human has reviewed or edited it)

## Design principles

### Rule quality checklist

Every Agent Rule should:
1. **Be actionable during development**: helps an agent decide correctly in that area
2. **Be preventive**: anticipates a common mistake before it happens
3. **Be specific**: names file paths, function names, concrete examples
4. **Be testable**: can be verified by reading the code
5. **Use consistent verb intensity**: MUST (required), NEVER (forbidden), SHOULD (recommended)
6. **Carry a brief rationale**: says why, or points at the source file

### Rule writing formula

```
- RULE: {subject} MUST/NEVER/SHOULD {action} - {rationale or file reference}
```

Good rules (examples, swap in your own stack):
- `- RULE: Route handlers MUST read the account id from the verified session - never from the request body or query string`
- `- RULE: NEVER run docker compose down -v unless you intend to delete all local data - the -v flag removes the database volume`
- `- RULE: Money columns SHOULD use numeric(12, 2) - never float, which drifts on sums`
- `- RULE: Pipeline stages MUST store the raw source file before transforming it - the raw file is the audit trail and the replay source`

Weak rules (drop or rewrite): "write good tests", "follow best practices", "be careful with
security", anything a linter already enforces.

### Consolidation principles

1. **One home per rule.** Each rule lives in exactly one ADR, the most relevant one.
2. **Cross-reference, don't duplicate.** If the Docker ADR owns a rule, the infrastructure
   ADR says "see ADR-NNN", it does not restate it.
3. **Security rules are sacred.** Never drop a rule about auth, data isolation, PII, or compliance.
4. **Generic advice gets dropped.** Common sense is not a rule.
5. **Best practices use SHOULD.** Non-critical improvements are recommendations.

### ADR → AGENTS.md propagation (critical)

**ADRs are the source of truth** (core ADR-001). `/docs-generate` reads ADR Agent Rules and
propagates them into area `AGENTS.md` and `README.md` files:

```
ADR Agent Rules → /docs-generate → AGENTS.md / README.md
```

**NEVER drop a rule from an ADR because it already appears in an AGENTS.md.** That is
backwards: the AGENTS.md copy was generated from the ADR. Remove it from the ADR and it
disappears from AGENTS.md on the next `/docs-generate` run.

When judging duplication:
- **ADR-to-ADR duplicate** → keep it in one ADR, cross-reference from the others
- **ADR-to-AGENTS.md "duplicate"** → not a duplicate, the ADR is the source → KEEP
- **Informational notes in an ADR** → if it helps agents in that area, KEEP; it propagates

### Rule categories (build this table from your registry)

Read `docs/adr/REGISTRY.md` and build a category → home-ADR table before analysis, so each
rule has an obvious home. The core ADRs always own these:

| Category | Home ADR |
|----------|----------|
| Documentation hierarchy, AGENTS.md/README.md, file naming | core ADR-001 |
| Agent protocol: context loading, workflow, testing before handoff | core ADR-002 |
| ADR numbering, registry, collisions | core ADR-003 |
| Plan lifecycle, required plan sections | core ADR-004 |
| Auth, database, frontend, testing, logging, CI/CD, infrastructure, data pipeline... | your own ADRs |

## Six-phase execution flow

### Phase 1: Discovery and research

Spawn 3 parallel Explore subagents:

```
Agent 1: Existing rules
- Read every ADR under docs/adr/
- Extract all Agent Rules, count per ADR
- Identify cross-references between ADRs
- Flag duplicate or overlapping rules

Agent 2: Code patterns (backend)
- Explore the backend for common patterns
- Identify patterns that should be rules but are not
- Note common mistakes in the code
- Check alignment between rules and actual code

Agent 3: Code patterns (frontend + infrastructure)
- Same as Agent 2 for the frontend and infrastructure code
```

Split differently if your repo has other top-level areas. Aggregate into one rule inventory.

### Phase 2: Analysis and categorization

For each ADR, put every existing rule into one bucket:

**DROP**:
- Generic common-sense advice
- Duplicates of a rule in another ADR (ADR-to-ADR only)
- Implementation details already enforced by code or a test
- Pure cross-references that add nothing
- Outdated rules that no longer apply

**KEEP WITH EDITS**:
- Add missing file paths
- Add MUST/NEVER/SHOULD
- Add rationale
- Improve clarity, make testable

**ADD**:
- Patterns found in code but not documented
- Common mistakes that should be prevented
- Security or compliance gaps
- Domain best practices (as SHOULD)

### Phase 3: Cross-ADR consolidation

- **Duplicates**: keep in the most relevant ADR, cross-reference from others
- **Conflicts**: resolve in favor of security and correctness
- **Gaps**: important patterns with no rule → propose a rule in the right ADR
- **Over-specification**: an ADR with too many rules → consider splitting into a child ADR

### Phase 4: Plan generation

Write the plan to `docs/developer/{slug}/active/YYYYMMDD-agent-rules-audit-plan.md`.
Resolve `{slug}` per core ADR-001: match `git config user.name` against the Developer
Identity table in root `AGENTS.md`; no table, no match, or an empty name means ASK the
human (and offer to add the row). Never guess:

- **Header:** date, purpose
- **Per-ADR sections:** current/proposed rule counts; DROP table (rule, reason);
  KEEP WITH EDITS (numbered, with edit and rationale); ADD (new rules with rationale)
- **Summary table:** current / kept / dropped / added / proposed per ADR
- **Footer:** files to modify, verification plan

### Phase 5: Human review

1. Show summary statistics: total current, total proposed, dropped and added by ADR,
   best practices added.
2. Highlight key changes: security rules preserved, major consolidations, new preventive rules.
3. Ask the human to review and edit the plan file.
4. **Wait for explicit approval.** Do not edit any ADR in this phase.

### Phase 6: Execution (only with `--execute`)

1. For each ADR: read the file, replace the Agent Rules section, update the frontmatter
   `updated:` date, write the file.
2. Report progress per ADR: kept / dropped / added.
3. Present totals before and after.
4. Suggest a `git diff` review, then tell the human that a `/docs-generate` run (theirs to
   start) will carry the updated rules into the AGENTS.md files.
5. Move the plan file to `docs/developer/{slug}/archived/`.

## Context to gather at start

```bash
ls docs/adr/*/*.md | head -50
ls .claude/skills/
ls docs/developer/*/active/*agent-rules* 2>/dev/null || echo "No existing plans"
```
