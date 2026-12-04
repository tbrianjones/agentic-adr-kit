# Agent Development Instructions

<!--
ROOT AGENTS.md TEMPLATE. Kept at docs/templates/AGENTS.root.md; the live copy is /AGENTS.md
(with /CLAUDE.md containing only `@AGENTS.md`).
- /docs-generate (run by the human) rebuilds /AGENTS.md from this structure and your ADRs
  (core ADR-001). It reads the existing /AGENTS.md as input and carries these HAND-MAINTAINED
  sections forward verbatim unless an ADR changed them: Boundaries, Chosen Tools, Default
  development loop, Testing Protocol, Git Workflow, Developer Identity, Feature Flags.
- No hand-maintained indexes (no Skills Index, no Key ADRs table): point to
  docs/adr/REGISTRY.md and .claude/skills/ instead (see Finding the Rules).
- Attention budget: about 300 lines (warn-only). Over budget? Move area detail into area
  AGENTS.md files or link to the ADR. Never delete a load-bearing rule to fit.
- Every rule cites its ADR in parentheses. Replace every {placeholder} and example row.
-->

## Scope

Universal rules for AI agents working on {product one-liner, for example "a scheduling and
billing system for small clinics"}. Area-specific rules live in local
AGENTS.md files; this file holds the rules that apply everywhere.

## On Startup

- Load only this file (via CLAUDE.md)
- Load a local AGENTS.md when entering an area (the parent chain loads automatically)
- Load skills from `.claude/skills/` only when the task matches a skill description
- Load README.md only when architecture detail is needed
- Never bulk-load documentation

## Default development loop

When asked to build, fix, or ship something non-trivial (core ADR-004):

1. If no plan exists, start with `/plan-ideate` (usually the human's first command). The approved plan is saved to
   `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md`.
2. The agent runs `/plan-harden` on every plan before writing any code, including a plan
   that came from somewhere else.
3. Build on a feature branch.
4. Follow the plan's Post-Development Checklist: tests, ADR updates (`/adr-create`,
   `/adr-update`), `/adr-audit`, `/review-team`, related tests, `/plan-capture`, `/land`.
5. `/land` verifies, commits, pushes, and opens a PR into `{staging}` (`--no-pr` stops after
   the commit).

The executing agent makes no ad-hoc commits; `/land` is the commit step (core ADR-002).
The agent never runs `/docs-generate`; it tells the human when a run is worth doing.

## Boundaries

<!-- STACK PROFILE: replace with your own. Source: core ADR-002 "Always / Ask First / Never". -->

### Always Do

- Use Docker for local development; never install dependencies on the host ({your Docker ADR})
- Make every schema change through {your migration tool, for example Drizzle or Prisma}; never auto-create schema ({your database ADR})
- Bind every request-derived value as a SQL parameter; never interpolate it into SQL text ({your database ADR})
- Store raw files from external data sources ({for example object storage, partitioned by day}) before transforming them ({your pipeline ADR})
- Deploy through CI/CD ({for example GitHub Actions}), never from a laptop
- Use `{your API client hook}` for frontend API calls; never raw `fetch` in components ({your frontend ADR})
- Use structured logging; scrub customer PII before any log line ({your logging ADR})
- Verify changes against the local disposable environment and CI (core ADR-002)
- Run the light pre-push gate before every push: lint touched files, the migration check only if a migration was added, tests related to touched files (core ADR-002)
- Use the Task Manager for work with more than 2 steps; run independent work as parallel subagents (core ADR-002)

### Ask First

- Host machine operations other than `git`, local Docker, `gh` (PRs and CI status), and the kit's two check scripts (`python3 scripts/check_adr_numbering.py`, `python3 scripts/check_docs_freshness.py`)
- Adding a new dependency (npm or other)
- Adding public API routes or changing auth middleware
- Changes to infrastructure code, database access policies, or an external data-source integration
- Creating or switching branches or worktrees: this needs the human's yes; the plan records the branch name

### Never Do

- Commit secrets or credentials
- Merge PRs (a human merges), or push to `{main}` (the production branch) (core ADR-002)
- Never push directly to the integration branch; open a PR into it
- Deploy, or touch any shared or production environment; deploys go through CI/CD and humans own production
- Log customer PII (names, addresses, emails, phone numbers)
- Push to a branch while a CI run is already in progress on it
- Run the full test suite or production build on a developer laptop; CI is the full gate (core ADR-002)
- Override an ADR rule or Chosen Tool silently; overrides follow core ADR-001 "Overriding an ADR"
- Allocate an ADR number by listing `docs/adr/`; claim it in `docs/adr/REGISTRY.md` (core ADR-003)
- Run data-reset scripts anywhere but your local environment

## Chosen Tools

Project-wide tool registry. `/plan-ideate` reads this table during its conflict sweep: when
proposing a new library, check here first. A second tool in an existing category is an
override (core ADR-001).

<!-- STACK PROFILE: example rows. Replace with your real stack; one row per category. -->

| Category | Tool | ADR | Notes |
|----------|------|-----|-------|
| Frontend framework | Next.js (App Router) + React | {ADR} | TypeScript strict mode; `package.json` is the source of truth for versions |
| Frontend styling | Tailwind CSS utilities | {ADR} | No CSS modules, no CSS-in-JS |
| Frontend charts | {your charting library} | {ADR} | Only sanctioned charting library |
| Backend | Node + TypeScript ({framework}) | {ADR} | |
| Database | PostgreSQL | {ADR} | |
| Migrations | {Drizzle / Prisma / Knex} | {ADR} | Never auto-create schema |
| External data source | {for example an external data-source API} via {client library} | {ADR} | Raw files stored before transform |
| Raw file storage | {object storage / local disk} | {ADR} | Daily partitions, content-hash dedup |
| Local dev | Docker Compose | {ADR} | |
| CI/CD | GitHub Actions | {ADR} | ADR numbering check on every PR (core ADR-003) |
| Unit tests | {Vitest / Jest} | {ADR} | |

## Feature Flags

Default is no flag; add one only when the human decides (core ADR-004).

## Testing Protocol (Before Handoff)

**This table is the only copy.** Other docs point here.

<!-- STACK PROFILE: replace with your real commands. Keep the CI-only markings. -->

| Command | Covers | Where it runs |
|---------|--------|---------------|
| `{lint command}` | Lint on touched files | Local (pre-push gate) |
| `{changed-tests command} {files}` | Tests related to the files you touched | Local (pre-push gate) |
| `{migration check}` | Migration check, only if a migration was added | Local (pre-push gate) |
| `python3 scripts/check_adr_numbering.py` | ADR numbering and registry | Local + CI |
| `{full backend suite}` | Everything | **CI only** |
| `{e2e suite}` | End-to-end | **CI only** |
| `{frontend suite + production build}` | Frontend | **CI only** |

Print `pre-push gate: lint ok | migrations ok | related N passed` before `git push`. Push once; no
second push until the previous CI run has reported.

## Git Workflow

```
feature/* --> {staging} --> {main}
```

`{staging}` is your integration branch (for example `develop` or `staging`). `{main}` is the
production branch. If the repo has no integration branch, `/land` stops after pushing the
feature branch and the human opens the PR; agents never open a PR into `{main}`.

- Branch from `{staging}`. Feature PRs go into `{staging}`; release PRs from `{staging}` into `{main}` are opened and merged by humans
- The executing agent makes no ad-hoc commits. `/land` commits on the feature branch, pushes, and opens the PR into `{staging}` unprompted
- A human merges PRs into `{staging}`. Agents push feature branches and open PRs, and never merge (core ADR-002)
- Agents NEVER target, merge into, or push to `{main}`
- Merge commits only. Never squash, never force push
- Every commit for planned work carries a `Plan:` line, plus an `ADR-Overrides:` trailer when the plan declares overrides (core ADR-004)
- If your attribution policy uses one, agent-assisted commits end with a `Co-Authored-By:` trailer
- Delete the feature branch after merge

## Developer Identity (Plan Paths)

Plans live under `docs/developer/{slug}/active/` and `.../archived/`. The slug comes from
`git config user.name`:

| `git config user.name` contains | Slug |
|---|---|
| "{Full Name}" | `{lastname}` |

Every skill and agent that writes under `docs/developer/` resolves the slug with this table
(rule owned by core ADR-001): match `git config user.name` against it. No table, no matching
row, or an empty name: ASK the human and offer to add the row. Never guess.

## Finding the Rules

Canonical indexes. Read the source, not a copy.

- **ADRs:** [`docs/adr/REGISTRY.md`](docs/adr/REGISTRY.md), every number, folder, title, and status. Consult it before asserting any architectural rule.
- **Skills:** `.claude/skills/{name}/SKILL.md`, auto-discovered from frontmatter. No hand-written index.
- **Areas:** the per-folder `AGENTS.md`. Entering a directory loads it and its parent chain.
- **Trust levels:** `docs/adr/` is truth; `docs/developer/*/active/` may drift; `docs/reference/` is generally accurate; `docs/developer/*/archived/` is history only (core ADR-001).

## Communication

- Show code examples over explanations
- Code comments explain *what* and *why*, not *how*
- Surface blockers immediately
- Give specific test instructions before handoff

## Meta

Generated: {YYYY-MM-DD} via /docs-generate ({full | incremental})
ADRs: {N} | Skills: {N} | Areas documented: {N}
