---
name: adr-audit
description: Audits the changed files on a feature branch against every ADR that applies to them and produces a prioritized findings report plus a compliance table. Use when user mentions adr audit, compliance check, ADR compliance, architecture review, pre-PR audit, or branch audit.
---

# ADR Compliance Audit

Source: core ADR-002 (Agent Development Protocol). Plan checks: core ADR-004 (Plan Lifecycle).

## When to use

Run before opening a PR to confirm a feature branch conforms to the architectural
decisions that apply to it. Output: a prioritized findings report and a compliance table
that proves which ADRs were checked.

## Workflow

### 1. Identify changed files

```bash
git diff --name-only origin/{base-branch}   # committed AND uncommitted tracked changes
git status --porcelain                      # untracked files (lines starting with ??)
```

Nothing is committed before `/land`, so the changed set is the working tree: the tracked
changes against `origin/{base-branch}` plus the untracked files. A commit-range diff
(`...HEAD`) would miss almost everything. Use your integration branch as `{base-branch}` (e.g. `develop` or `staging`; if the repo has
no integration branch, diff against the production branch, though agents never open a PR into it). Group the
results by area (backend, frontend, infrastructure, data pipeline, migrations, tests, CI).

### 2. Map files to ADRs

Build the mapping from `docs/adr/REGISTRY.md` (each row gives an ADR's number, folder,
title, and status, so you can find the file), the ADR files themselves (their `tags` and
Agent Rules say what they govern), and the area `AGENTS.md` files (each names the ADRs that
govern its area). Read the actual ADR when unsure about a specific rule. Example shape:

| Changed area | Applicable ADRs |
|---|---|
| database models / schema | your database ADR, your audit-trail ADR |
| API routes | your auth ADR, your API ADR, your testing ADR |
| migrations | your database ADR |
| tests | your testing ADR |
| frontend pages / components | your frontend ADR |
| data pipeline | your logging ADR, your pipeline ADR |
| infrastructure / CI | your infrastructure ADR, your CI/CD ADR |
| `docs/`, `AGENTS.md`, `.claude/` | core ADR-001, core ADR-002 |
| `docs/adr/` | core ADR-003 |
| the plan document (`docs/developer/{slug}/active/`) | core ADR-004 |

### 3. Check compliance

For each applicable ADR, check the diff against its `- RULE:` lines. A file appearing in
the diff does not mean every rule was violated. Flag only actual gaps.

Always check the core ADRs when their areas are touched:
- **Core ADR-001 (Documentation):** new area without `AGENTS.md`/`CLAUDE.md`? A rule written
  only into an `AGENTS.md` with no ADR home? Plan file outside `docs/developer/{slug}/`?
- **Core ADR-002 (Agent Protocol):** tests run before handoff? Plan exists for non-trivial work?
- **Core ADR-003 (Numbering):** new ADR without a `docs/adr/REGISTRY.md` row in the same commit?
- **Core ADR-004 (Plan Lifecycle):** always checked for planned work. Find the plan in core
  ADR-004's order: newest matching file in `docs/developer/{slug}/active/` (slug rule: core
  ADR-001), then `docs/developer/*/active/`, then `docs/developer/{slug}/archived/` for a plan
  already captured, then `.claude/plans/`, then `~/.claude/plans/`; say which file you used,
  and report loudly if none exists. `~/.claude/plans/` is shared by every project on the
  machine: before using a file from it, show the human its path and first heading and get a
  yes, and never copy one into the repo without that yes. Then check:
  - Every required section from `docs/templates/plan.md` is present, in order (a section
    that does not apply says so in one line).
  - Every row in `## Deliberate ADR Overrides` has a matching edit to that ADR file in the
    diff (or the section reads `None. Feature complies with all relevant ADRs and Chosen Tools.`).
  - Every row in "ADRs to Update or Create" has a matching ADR file change in the diff, or
    a recorded reason why not.

Then apply the stack-specific checks in **Stack profile** below.

### 4. Check test coverage

- New routes are registered in your auth-boundary test (or equivalent)?
- New data-scoped tables have isolation tests?
- Changed calculations have unit tests with expected values?

### 5. Generate the report

| Severity | Criteria |
|---|---|
| **CRITICAL** | Security gap, data isolation breach, PII leak, auth bypass |
| **MODERATE** | Missing audit trail, test coverage gap, schema rule violation |
| **MINOR** | Style or convention issue with no functional impact |

```markdown
# ADR Compliance Audit: <branch-name>

## Finding N: <SEVERITY>: <Title> (ADR-XXX)

**ADR-XXX rule:** <exact rule quoted>
**Root cause:** <what is missing and why>
**Files to change:**
1. `path/file.ts:LINE`: add/change X
**Code snippet:** before / after

---

## What is fully compliant

| Area | ADR | Status |
|------|-----|--------|
| ... | ... | pass |

## Implementation order
1. ...
```

Always include the compliance table. It confirms the coverage scope.

## Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with the checks your own ADRs require. -->

- **Database / migrations** (e.g. Postgres + Drizzle, Prisma, Knex):
  schema changes go through a migration file, never auto-create; money columns use a
  fixed-precision numeric type, never float; new tables have the audit columns your ADR requires.
- **Data access:** if you store data for more than one owner, every query filters by the
  owning key your ADR names (for example an account id); JOINs filter on both sides; that key
  never comes from the request body.
- **API:** new routes have an auth boundary test; error shape matches your API ADR.
- **Frontend** (e.g. Next.js/React): API calls go through your one sanctioned client;
  styling and icon libraries are the sanctioned ones only.
- **Logging:** structured logger only; no customer PII (names, addresses, emails, phones) in logs.
- **Data pipeline** (e.g. payout files and calendar sync payloads from a payment processor or calendar provider API): raw file stored (e.g. in
  object storage) before transform; dedup by content hash; stage contracts preserved.
- **Infrastructure / CI** (e.g. GitHub Actions, a cloud provider of your choice): changes as code
  only; deploys through CI only.

## Verification

- Zero CRITICAL violations before PR submission
- MODERATE/MINOR items documented in the report
- Compliance table present, listing every applicable ADR

## Tips

- **Read the diff, not just filenames.** A file can be touched without creating an ADR gap.
- **Use focused diffs on large files:** `git diff origin/{base-branch} -- path/to/file` (untracked files: read them whole)
- **Do not invent violations.** If unsure, read the ADR before reporting.
- **One finding per gap**, even when several files are affected.
- **Check every new table/model**, not just the ones mentioned in commit messages.

## Common misses (examples, adapt to your ADRs)

| Area | What agents forget |
|---|---|
| New tables | Audit columns (`created_by` / `updated_by`) |
| New API routes | Entry in the auth-boundary or response-contract test |
| New migrations | Access policies and a deliberate `down`/rollback decision |
| Multi-table queries | Owning-key filter on **both** sides of the JOIN |
| New ADRs | Registry row missing from the same commit |
| Plan overrides | Declared override with no edit to the overridden ADR |

## See also

- `/review-team`: multi-reviewer review of the same branch
- `/adr-rules-audit`: when the audit shows the rules themselves are vague or missing
