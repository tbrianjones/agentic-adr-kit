# ADOPT.md: install Decision-Driven Development in this repo

You are an AI coding agent. A human gave you this folder and asked you to adopt its standard
and structure in their repository. This file is your brief. Read it fully before doing anything.

**What you are installing:** an ADR-driven, agent-first development system. Architecture
Decision Records (ADRs) are the source of truth. Agent instruction files (`AGENTS.md`) and
workflow skills are generated from them. Every feature goes through
`/plan-ideate -> /plan-harden -> build -> /adr-audit + /review-team -> /plan-capture -> /land`, and every
cycle creates or updates ADRs. `GUIDE.pdf` is the human's overview; the four files in
`core-adrs/` are the full rules. Read all four core ADRs before you propose anything.

The kit sits in the repo's root folder as `decision-driven-development/`. Every kit path in this file
(`core-adrs/`, `templates/`, `.claude/skills/` and so on) is relative to that folder; paths that
start with `docs/`, `scripts/` or `.claude/settings.json` are the repo's own.

## Ground rules

- **Propose first, write second.** Phases 1 and 2 are read-only. Write nothing until the human approves your install plan.
- **Merge, never clobber.** If the repo already has `CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `docs/`, ADRs, or `.claude/` skills or agents, merge into them. Show the human every merge before you make it.
- **Branches need a yes, during the install.** Ask before creating or switching branches, and do not push or open a PR for the install unless the human asks. After the install, the repo's own git workflow in root `AGENTS.md` governs (core ADR-002).
- **`example-adrs/` is reference only.** Never copy those files into the repo's `docs/adr/`. Read them to learn the shape of a good ADR.
- **`starter-adrs/` is installable, but never as-is.** Each starter is a common engineering decision (telemetry, product analytics, monitoring, testing, CI/CD, local dev, data fixups, change logs, security scanning). You propose the ones that fit, then rewrite each to match how this repo actually works before it lands.
- **Never invent reasons.** When you write an ADR from existing code, the "why" comes from the human or from evidence (commit messages, PR text, comments). If you can't find it, write "Reason not recorded" and ask.
- **Install no dependencies.** The kit needs none. The two scripts use only the Python 3.8+ standard library.

## Phase 1: Survey (read-only)

Find out, and write down:

| Question | Where to look |
|---|---|
| Stack: languages, frameworks, database, migration tool, test runners, package manager | manifests, lockfiles, config files |
| Code areas worth their own `AGENTS.md` | top-level and second-level source folders |
| Existing agent docs | `CLAUDE.md`, `AGENTS.md`, `.cursor/`, `.github/copilot-instructions.md`, `GEMINI.md` |
| Existing ADRs or design docs, and how they are numbered | `docs/`, `adr/`, `architecture/`, wiki exports |
| Existing `.claude/skills/` and `.claude/agents/`, and any name collisions with this kit | `.claude/` |
| CI system and existing workflows | `.github/workflows/`, other CI config |
| Git workflow: default branch, integration branch, PR rules | `git branch -a`, branch protection notes, README |
| Developer name for plan paths | `git config user.name` (gives the `docs/developer/{slug}/` slug) |
| Test, lint and build commands | `package.json` scripts, `Makefile`, CI steps |

## Phase 2: Propose the install plan (read-only)

Present one plan to the human:

1. **A file table**: every file you will create, merge, or leave alone, with its source in this kit.
2. **ADR numbering**: the core ADRs become 001 to 004 in `docs/adr/dev-process/`. If those numbers or that folder are taken, propose a mapping, and list every cross-reference you will update: the "core ADR-00N" tokens, bare "001-004" ranges, `depends_on:` lists, and the default paths such as `docs/adr/dev-process/001-documentation-system.md` that some agents and scripts name. Find them with `grep -rnE "core ADR-00|dev-process/00|001-004|depends_on" decision-driven-development/.claude decision-driven-development/core-adrs decision-driven-development/starter-adrs decision-driven-development/templates decision-driven-development/scripts`.
   **Existing ADRs:** the numbering check requires every file in `docs/adr/` to be named `NNN-kebab-title.md` (three digits) with an `id:` frontmatter field that matches. If the repo already has ADRs in another shape (for example `0001-title.md`, or no frontmatter), propose how to convert them: rename to three digits, add frontmatter (`id`, `title`, `status`, `date`), keep their content, and add each one to the registry. Never renumber without showing the human the mapping first.
3. **Stack profile answers**: every kit file with a stack profile block, and what you will put in each one, from the survey. Find them with `grep -rli "stack profile\|fill in your own" decision-driven-development/.claude decision-driven-development/core-adrs decision-driven-development/starter-adrs decision-driven-development/templates`.
4. **Reviewers**: the 22 reviewers in `.claude/agents/team-members/`. Recommend dropping any that clearly don't apply (for example, `iac-infrastructure-specialist` with no infrastructure-as-code). The human decides.
5. **Starter ADRs**: for each file in `starter-adrs/`, say install, adapt, or skip, and why. Recommend skipping any the repo has no use for yet (for example, no deploys yet means no CI/CD starter). For each one you'd install, list what you'll change to match the repo.
6. **First ADRs**: 3 to 8 decisions already visible in the code that no starter covers (database and migrations, frontend and backend stack, how external data comes in, logging and PII, auth), each with the one question you need the human to answer about why.
7. **Guardrails (propose by default, ask first)**: core ADR-002 recommends deny rules in `.claude/settings.json`, a hook that blocks pushes and merges to the production branch, and branch protection. The kit ships a starter deny list at `templates/settings.example.json`. Always propose both of these: (a) merging its deny rules into `.claude/settings.json`; and (b) asking the human to turn on branch protection for the production branch on their Git host (require a pull request and passing checks). Say why both, in these words: It blocks the common forms of force pushes, direct pushes to the production branch (bare, quoted, or in a refspec), pushes that name no branch (`git push`, `git push origin`, a push ending in `HEAD`, `--all`, `--mirror`), every push written as `git -C` or `git -c` (the patterns cannot reliably read the branch in those), skipping git hooks (`--no-verify`, `git commit -n`), `gh pr merge` and merge calls through `gh api`, changing a PR's base branch, opening a PR that targets the production branch, staging everything at once (`git add .`, `git add -A`), staging common secret files with `git add` (`.env`, `.env.local`, `.env.production`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys), and reading secret files in any folder with the file-read tool (`.env`, `.env.local`, `.env.development`, `.env.staging`, `.env.production`, `.env.test`, `.env.*.local`, `.envrc`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys; `.env.example` stays readable). It cannot catch the same action written another way (a wrapper shell such as `bash -c`, a script, an alias, `cat` on a secret file, or `git add .` sweeping in a secret file that `.gitignore` misses), and `gh pr create` with no `--base` targets the repo's default branch. So branch protection on the Git host is the real control, the repo's default branch should be the integration branch (or `/land` always passes `--base`), and a pre-tool hook that resolves the real target branch is the recommended next layer. Show the human, and get a yes on, two more things. First, the deny rules are written for `main`/`master`: you replace those with the real production branch AND add the same push rules (`git push * {branch}`, `* {branch} *`, `*:{branch}`, `*:{branch} *`, `*refs/heads/{branch}*`, and the quoted forms `*"{branch}"*`, `*'{branch}'*`, `*:{branch}"*`, `*:{branch}'*`) for the integration branch, because agents open PRs into it and never push to it directly. Second, four kit skills pre-approve a narrow set of shell commands for themselves through `allowed-tools`: `/land` (git status, diff, log, fetch, rev-parse, branch name, add, commit, `git merge origin/*`, a push of a named feature branch, `gh pr create`, `gh pr view`, and read-only `gh run` commands), `/plan-capture` and `/plan-harden` (read-only git: status, log, diff, branch name, `git config user.name`), and `/plan-ideate` (the same read-only git plus `git branch --list` and `gh run list`). Read each skill's `allowed-tools` line and show it verbatim so the grant is approved knowingly. Three agents carry an unrestricted `Bash` tool grant by design (`adr-generator`, `docs-planner`, and the `qa-engineer` reviewer); show the human those three `tools:` lines too. Never change permission settings without an explicit yes. Only if the human declines, record each as a follow-up.
8. **Questions**: anything you could not settle from the repo.

Wait for approval. Apply the human's changes to the plan before Phase 3.

## Phase 3: Install

In this order:

1. **Folders and templates.** Create `docs/adr/{domain}/`, `docs/developer/{slug}/active/` and `archived/`, `docs/reference/`, and `docs/templates/`. Copy `templates/adr.md`, `templates/plan.md`, `templates/AGENTS.root.md`, `templates/AGENTS.area.md` and `templates/README.area.md` into `docs/templates/`. The skills and agents read them from there: `plan.md` is the one definition of a development plan, and `adr.md` is the shape of every ADR. Keep templates out of `docs/adr/` so the numbering check never sees them.
2. **Core ADRs.** Copy `core-adrs/*.md` to `docs/adr/dev-process/`. Replace "core ADR-00N" with the final ADR IDs everywhere, including in the skills and agents you copy below. Fill each core ADR's Stack profile block.
3. **Registry.** Create `docs/adr/REGISTRY.md` from `templates/REGISTRY.md`. Convert any existing ADRs as approved in Phase 2, then add a row for every core ADR and every ADR the repo already had, and update the registry's "Available" line.
4. **Root agent docs.** Create or merge the root `AGENTS.md` from `docs/templates/AGENTS.root.md`. Fill it from the survey: Boundaries (Always, Ask First, Never), a Chosen Tools table built from the real dependencies, the real test and lint commands, the git workflow, and the Developer Identity table. Make the root `CLAUDE.md` exactly one line, `@AGENTS.md`. If `CLAUDE.md` already had content, move it into `AGENTS.md` first.
5. **Skills and agents.** Copy `.claude/skills/*` (12 skills) and `.claude/agents/*` (9 helper agents and the approved reviewers). On a name collision, stop and ask. Fill every Stack profile block. Leave the procedure text alone apart from the ADR ID replacements.
6. **CI checks.** Copy `scripts/check_adr_numbering.py` and `scripts/check_docs_freshness.py` to the repo's `scripts/`. Add the jobs from `scripts/ci-adr-numbering.yml` and `scripts/ci-docs-freshness.yml` to CI, or record them as a follow-up if the repo has no CI. The freshness check fails every PR once docs are over 30 days old; when it fires, a human runs `/docs-generate`, and agents do not run it on their own to turn a PR green.
7. **Guardrails.** If approved, merge the deny rules from `templates/settings.example.json` into `.claude/settings.json` (create it if missing, keep every existing rule), with the production branch name filled in and the same push rules added for the integration branch. Do not copy the template file itself. Ask the human to turn on branch protection on their Git host, or record either item as a follow-up if they declined.
8. **Area docs.** For fewer than about 10 ADRs, hand-write `AGENTS.md` (from `docs/templates/AGENTS.area.md`) only for the 2 or 3 most important code areas, each with a one-line `CLAUDE.md` holding `@AGENTS.md`. At about 10 ADRs, `/docs-generate` takes over.

## Phase 4: Starter ADRs and first ADRs

**Starters first.** For each approved starter:
1. Claim the next number from `docs/adr/REGISTRY.md` and pick the domain folder (for example `dev-process/`, `cloud/`, `data/`).
2. Copy it to `docs/adr/{domain}/NNN-title.md`. Set `id:` to the new number and `status: Proposed` (never leave `status: Starter`; the numbering check rejects it). Set `date`, `impact` and `supersedes` per `docs/templates/adr.md`, rewrite `depends_on` to the repo's real ADR numbers, replace every `Sxx` reference in the body text with the new ADR number (starters cite each other; for example S05 and S06 point at each other), and delete the "Starter ADR" note at the top.
3. Rewrite it to match the repo: fill the Stack profile, change every rule that does not match how the repo works (or that the human wants changed), and delete rules that do not apply. A starter that says one thing while the code does another is worse than no ADR.
4. Add the registry row and update the "Available" line, show the human the result, and set `status: Accepted` only when they approve.

**Then first ADRs.** For each approved first ADR, run `/adr-create`. It claims the number from the registry and
writes the ADR from `docs/templates/adr.md`. Ask the human the "why" questions while you
draft. Keep each first ADR short and honest: what was decided, what it rules out, and three to
six `- RULE:` lines an agent can follow.

## Phase 5: Verify and hand off

1. Run `python3 scripts/check_adr_numbering.py`. It must pass.
2. Run `python3 scripts/check_docs_freshness.py`. A warning about missing metadata is expected until the first `/docs-generate` run.
3. If guardrails were installed, confirm `.claude/settings.json` is valid JSON and its deny list names the real production branch and the integration branch, and ask the human whether branch protection is on.
4. Confirm each of the 12 skills is listed in Claude Code (`/plan-ideate`, `/plan-harden`, and so on).
5. The installed files no longer need the kit folder. Ask the human whether to delete `decision-driven-development/` or keep it out of commits (for example in `.git/info/exclude`). Never delete it without a yes, and never commit it.
6. Report to the human: what you installed and merged, which Stack profile answers you guessed, what is still open, and the next step:

> Next: start your next feature with `/plan-ideate`. I'll harden the plan, build, run the reviewers, update or create ADRs along the way, and land the work as a PR into your integration branch for you to merge. Run `/docs-generate` yourself once you have about 10 ADRs, then every few weeks. CI will remind you.

## Don't

- Don't run `/docs-generate` during the install. It needs real ADRs first.
- Don't backfill dozens of ADRs from code in one pass. A few honest ones beat many guessed ones, and every new feature adds more with real reasons.
- Don't rewrite the core ADRs to match how the repo works today. Where the repo breaks a core rule, list it for the human as a deliberate override (core ADR-001, "Overriding an ADR").
- Don't copy anything from this file into the repo. It is install instructions, not a standard.
