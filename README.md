# Decision-Driven Development

**Agents run the whole build. Your architecture decisions run the agents.**

TBJ · v1 · November 2026

This is the system behind a production SaaS that AI agents build almost entirely on their own:
2M+ lines of code and tests, 45,000+ automated tests and 1,000+ merged pull requests in about a
year.

You write each architectural decision down once, as an ADR (Architecture Decision Record). The
new part: every ADR ends in **Agent Rules**, short `RULE:` lines that state what an agent must
always or never do. The rules load on their own in every folder they govern, every plan is
checked against them, and every change is audited against them.

So agents plan, build, test, review and open the pull request themselves, and they still build
the system you designed. The more you decide, the more you can hand over. In a settled area of the
codebase, give an agent a feature and trust it to finish.

You keep two jobs: making the decisions, and owning production.

## Use it

1. Read `GUIDE.pdf` (4 pages).
2. Put this folder, named `decision-driven-development`, in your repo's root folder and open
   Claude Code in your repo.
3. Give it this prompt:

   > Read decision-driven-development/ADOPT.md and implement this standard and structure in my repo. Propose the plan first.

After that, start each new feature with `/plan-ideate`. Claude handles the rest.

## What's here

| Path | What it is | Who it's for |
|---|---|---|
| `GUIDE.pdf` | The human overview (source: `guide.html`) | You |
| `ADOPT.md` | Install steps | Your agent |
| `core-adrs/` | The 4 ADRs that define this system, installed as your ADR-001 to 004 | Both |
| `starter-adrs/` | 9 common engineering decisions your agent installs and rewrites for your repo: telemetry, analytics, monitoring, testing, CI/CD, Docker dev, data fixups, change log, security scanning | Your agent, with your approval |
| `example-adrs/` | 7 example ADRs showing what good ones look like. Reference only | Both |
| `templates/` | ADR, plan, root and area `AGENTS.md`, area `README.md` (installed to `docs/templates/`), plus the registry (to `docs/adr/`), `CLAUDE.md`, and `settings.example.json`, a starter deny list (see Guardrails) | Your agent |
| `.claude/skills/` | 12 workflow skills: `plan-*`, `adr-*`, `docs-*`, `review-team`, `land`, `skill-author` | Your agent |
| `.claude/agents/` | 9 helper agents that write ADRs, plan and generate the agent docs, and check them | Your agent |
| `.claude/agents/team-members/` | **A 22-member review team.** Specialists in architecture, security, APIs, frontend, performance, infrastructure, CI/CD, reliability, data pipelines, statistics, domain logic, compliance, UX, testing and docs, plus a CEO, CFO, CTO, product lead, your lead architect, and a contrarian who challenges everyone else's findings. `/review-team` picks the ones a change needs and runs them in parallel | Your agent |
| `scripts/` | CI checks: ADR numbering and docs freshness | Your CI |
| `LICENSE` | MIT license | You |

## Guardrails

Agents never merge, and humans own production. `templates/settings.example.json` is a starter
deny list that the install merges into `.claude/settings.json` with your yes. It blocks the
common forms of:

- force pushes, direct pushes to the production branch, and pushes that name no branch or are
  written as `git -C` / `git -c`
- skipping git hooks
- `gh pr merge`, changing a PR's base, and opening a PR that targets the production branch
- staging everything at once (`git add .` / `-A`), and staging or reading common secret files in
  any folder (`.env.example` stays readable)

A deny list cannot catch the same action written another way (`bash -c`, a script, an alias), and
`gh pr create` with no `--base` targets your default branch. Branch protection on your Git host is
the real control: make the integration branch your default (or have `/land` always pass
`--base`), and add a pre-tool hook that resolves the real target branch as the next layer.

## License

MIT. See `LICENSE`.
