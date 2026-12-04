# Agentic ADR Kit

TBJ · v1 · November 2026

An ADR-driven, agent-first way to build software. You write down architectural decisions once,
as ADRs, and AI agents follow them everywhere. The agent docs, the planning workflow and the
review team are all built around those ADRs.

## Use it

1. Read `GUIDE.pdf` (4 pages).
2. Put this folder, named `agentic-adr-kit`, in your repo's root folder and open Claude Code in your repo.
3. Give it this prompt:

   > Read agentic-adr-kit/ADOPT.md and implement this standard and structure in my repo. Propose the plan first.

After that, start each new feature with `/plan-ideate`. Claude handles the rest.

## What's here

| Path | What it is | Who it's for |
|---|---|---|
| `GUIDE.pdf` | The human overview (source: `guide.html`) | You |
| `ADOPT.md` | Install steps | Your agent |
| `core-adrs/` | The 4 ADRs that define this system, installed as your ADR-001 to 004 | Both |
| `starter-adrs/` | 9 common engineering decisions your agent installs and rewrites for your repo: telemetry, analytics, monitoring, testing, CI/CD, Docker dev, data fixups, change log, security scanning | Your agent, with your approval |
| `example-adrs/` | 7 example ADRs showing what good ones look like. Reference only | Both |
| `templates/` | ADR, plan, root and area `AGENTS.md`, area `README.md` (installed to `docs/templates/`), plus the registry (to `docs/adr/`), `CLAUDE.md`, and `settings.example.json`, a starter deny list merged into `.claude/settings.json` with your yes. It blocks the common forms of force pushes, direct pushes to the production branch, pushes that name no branch or are written as `git -C`/`git -c`, skipping git hooks, `gh pr merge`, changing a PR's base or opening a PR that targets the production branch, and staging or reading common secret files in any folder (`.env.example` stays readable). It cannot catch the same action written another way (`bash -c`, a script, an alias), and `gh pr create` with no `--base` targets the default branch, so branch protection on your Git host is the real control, your default branch should be the integration branch (or `/land` always passes `--base`), and a pre-tool hook that resolves the real target branch is the next layer | Your agent |
| `.claude/skills/` | 12 workflow skills: `plan-*`, `adr-*`, `docs-*`, `review-team`, `land`, `skill-author` | Your agent |
| `.claude/agents/` | 9 helper agents for ADRs and docs, and 22 specialist reviewers in `team-members/` | Your agent |
| `scripts/` | CI checks: ADR numbering and docs freshness | Your CI |
| `LICENSE` | MIT license | You |

## License

MIT. See `LICENSE`.
