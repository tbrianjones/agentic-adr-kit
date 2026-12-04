# Team-member reviewers

Read-only reviewer agents. `/review-team` discovers every file in this folder, suggests the ones that match the changed files, spawns them in parallel, then runs `contrarian-architect` as a second pass over their findings. Each one can also be called on its own by name.

Add a reviewer by dropping a new `{name}.md` here with frontmatter `name`, `description` (with "Triggered by ..." keywords), `tools: Read, Grep, Glob`, and `model`. Delete the ones you will never use.

| Reviewer | Purpose | When `/review-team` suggests it |
|----------|---------|---------------------------------|
| `api-design-reviewer` | REST conventions, auth boundaries, schemas, errors, pagination | API route or request/response schema files changed |
| `ceo` | Business value, customer impact, strategic coherence | Large or user-facing features, roadmap-level changes |
| `cfo` | Infra cost, unit economics, ROI of the work | New paid services, infra sizing, anything that changes spend |
| `contrarian-architect` | Challenges assumptions and over-engineering | Always, as the second pass over other reviewers |
| `cto` | Technology choices, build vs buy, scalability | New dependencies, new subsystems, architecture shifts |
| `data-compliance-attorney` | Privacy law (including health privacy) and AI law, then provider terms; PII, retention, logging | Code touching patient and client PII, logs, data retention, AI features |
| `data-pipeline-specialist` | ETL integrity, raw storage, sync state, dedup, validation | Feed ingestion, transforms, sync jobs |
| `data-science-algorithm-specialist` | Statistics and ML review for appointment-demand forecasting, no-show prediction, reminder-timing experiments and payout anomaly detection: leakage, validation, edge cases, uncertainty | Any statistical, forecasting, prediction or ML code |
| `devops-cicd-specialist` | CI workflows, deploy config, environment isolation | `.github/workflows/`, Dockerfiles, deploy scripts |
| `domain-logic-reviewer` | Business-logic correctness vs the ADR: calculations, state machines, units, time zones, currency, idempotency, identifier mapping | Business calculations, status/state handling, money or date math |
| `frontend-architect` | Component structure, Next.js patterns, data fetching, hydration | Frontend pages and components |
| `iac-infrastructure-specialist` | IaC safety: IAM, network exposure, sizing, cost, state and drift | Infrastructure-as-code files changed (Terraform, Pulumi, AWS CDK) |
| `performance-engineer` | N+1 queries, indexes, re-renders, pagination, memory | Query-heavy code, list pages, large data paths |
| `product-leader` | Does it solve the stated problem, scope vs plan, acceptance criteria | Any feature with a plan in `docs/developer/{slug}/` |
| `qa-engineer` | Executes verification against the local stack, reads CI logs and artifacts, captures proof | Verifying a change works (the only reviewer that runs commands; local and CI only) |
| `qa-strategist` | Test quality: pyramid, isolation, flakiness, coverage gaps | Test files changed, or code changed without tests |
| `security-auditor` | OWASP Top 10, injection, auth bypass, secrets exposure | Auth, input handling, secrets, external calls |
| `sre-reliability-engineer` | Health checks, monitoring, alarms, graceful degradation | Background jobs, external integrations, anything that runs unattended |
| `tbj-architect-and-cto` | TBJ's lead-architect voice: first principles, root cause, simpler version | Any non-trivial change or plan (use as is, or rewrite in your own voice) |
| `technical-architect` | ADR compliance, coupling, separation of concerns, tech debt | Most code changes; pairs with `/adr-audit` |
| `technical-writer` | Documentation drift: stale ADRs, AGENTS.md, README, plans | Any change that alters a rule, path, or workflow (see core ADR-001) |
| `ux-usability-reviewer` | Loading, error and empty states, flows, accessibility | UI changes |

## Notes

- Reviewers are read-only (`Read, Grep, Glob`), except `qa-engineer`, the only reviewer with shell access (`Bash`). Its file tells it to run commands only against the local stack and CI output. That limit is an instruction, not a technical restriction: if your repo needs a hard limit, scope its `Bash` grant in your Claude Code permission settings (for example allow only `docker compose` and `gh run` commands). Deployed environments are verified by a human.
- Each file has a `## Stack profile (fill in for your stack)` block where it names tools. Replace those examples with yours.
- Keep the review checklists. They are the value; trim domains you do not have.
