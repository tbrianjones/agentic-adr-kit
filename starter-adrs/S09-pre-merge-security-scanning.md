---
id: S09
title: Pre-Merge Security Scanning
status: Starter
date: 2026-11-09
tags: [ci, security, secrets, dependencies, iac]
depends_on: [002]
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - The scanners you choose for secrets, dependencies and infrastructure code.
> - Which scans block a merge from day one and which start as informational.
> - How often dependency updates are reviewed, and who reviews them.
> - The branches whose PRs are scanned.

# Context

Code review catches design problems. It is bad at three things that cause real incidents:

1. **Secrets in commits.** A key pasted into a config file or test fixture lands in git history. Once pushed, deleting the line does not remove it; anyone with a clone has it.
2. **Vulnerable dependencies.** A package with a published vulnerability can sit in a lockfile for months because nobody looks.
3. **Infrastructure misconfiguration.** Infrastructure code that compiles can still create a public storage bucket, a wildcard permission or an open network rule.

All three are cheap to detect before merge and expensive after. A pre-merge scan is the last point where a leaked secret has not yet reached the shared history.

Pre-commit hooks help, but they can be skipped and are not installed everywhere. CI is the one place every change passes through.

# Decision Drivers

- Detect before merge, when fixing costs minutes instead of an incident
- Enforced for every PR, not dependent on each laptop's setup
- Low false-positive rate on anything that blocks, so people do not learn to ignore it
- Small CI time cost
- Findings must be acted on, not left as a permanently red check

# Decision

PRs run three scans in CI: secret detection, dependency vulnerability checks, and infrastructure-code analysis (the last only when infrastructure code changes). Secret detection blocks from day one. The other two may start informational while existing findings are triaged, then become blocking.

| Scan | What it checks | Mode | When |
|---|---|---|---|
| Secret detection | The PR diff for credentials, keys and tokens | Blocking | Every PR |
| Dependency vulnerabilities | Lockfiles against known-vulnerability databases | Informational, then blocking on high severity | Every PR, plus a scheduled run |
| Infrastructure analysis | Infrastructure code (or its rendered templates) against security rules | Informational, then blocking | Every PR that touches infrastructure code |

## Rolling out a scan with existing findings

Run against an existing repo for the first time, a scanner usually finds a pile of old issues. Blocking on them at once turns every PR red, and hiding them is worse. A required check that is skipped or disabled must never count as passed.

1. Add the scan as informational and record the backlog count in this ADR.
2. Triage each finding: fix it, or suppress it inline with a written reason.
3. Flip to blocking when the backlog is zero. Update this ADR in the same PR.

If a scan has to stop running, take it out of the required checks and note here that it is off. Otherwise make it run. There is no state in which a scan is off and still reported as passing.

## When a secret is found

| Finding | Action |
|---|---|
| Real credential | Before anything else, revoke or replace it with the provider that issued it. Next, take it out of the diff. Only then push again. |
| Not a secret (placeholder, example value) | Change the string so it no longer looks like a credential, or record a reviewed exception with a reason |

Exposure happens at the moment of the push, so replacing the credential comes first; deleting the line afterwards cannot take back what was already sent. Never rewrite history to hide it. Rotation is what actually closes the leak, while rewriting history breaks everyone else's clones and copies survive in forks and caches anyway.

## Dependency updates

A person reviews dependency updates on a fixed schedule (for example every two weeks; pick your own). Minor and patch updates go into one grouped PR. Each major version is a planned upgrade with a PR of its own. Updates that nobody reviews give no protection.

## Pin the tools

Pin each scanner, linter and CI action to an exact version, and pin third-party CI actions to a commit. Raise a pin only in a PR of its own, and triage whatever the new version newly reports before that PR merges.

# Alternatives Considered

## Pre-commit hooks only
- Pros: catches issues before they leave the laptop.
- Cons: anyone can bypass them, many machines never install them, and PRs from forks never run them.
- Why rejected as the only control. Recommended in addition to CI.

## Periodic full-repo audits
- Pros: no per-PR cost.
- Cons: finds a leaked secret weeks after it shipped.
- Why rejected: detection after merge is the expensive case.

## Wait until an incident
- Pros: nothing to build or run today.
- Cons: one leak means replacing keys, tracing what was exposed and writing to affected clinics, which costs far more than a few CI jobs.
- Why rejected: before merge is the cheap moment to catch these problems.

# Consequences

**Positive:**
- Leaked credentials are caught before they reach the shared branch.
- Known-vulnerable packages and unsafe infrastructure show up while the PR is still open, instead of in a later audit.
- One documented response to a secret finding, so nobody improvises under pressure.

**Negative:**
- A little CI time per PR.
- Ongoing work: reviewing dependency updates and triaging new findings.
- Inline suppressions clutter the code a little, though each stated reason also tells the next reader why that finding is safe.

# Agent Rules

- RULE: Never commit a real secret, key or token, including in tests, fixtures and examples. Use obvious placeholders and environment variables.
- RULE: If a real secret is found, rotate or revoke it first, then remove it from the diff, then re-push. Never rewrite shared history to hide it.
- RULE: Never bypass, skip or disable a scan to get a PR merged. Fix the finding or record a reviewed exception with a reason.
- RULE: Suppress an infrastructure or dependency finding only inline, with a comment explaining why it is safe.
- RULE: In the PR that moves a scan between informational, blocking and off, also update this ADR and the root AGENTS.md.
- RULE: A required check that is skipped or disabled must never count as passed. Remove it from the required checks (and record it here as off) or make it run.
- RULE: Pin every scanner, linter and CI action to an exact version. Raise a pin in its own PR and triage what it newly reports.
- RULE: Review dependency updates on the set schedule: minor and patch updates grouped into one PR, each major version upgraded in a PR of its own, never mixed into feature work.

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- CI: e.g. GitHub Actions; scans run as parallel jobs in the PR workflow.
- Secret scanner: e.g. an open-source secret scanner run on the PR diff.
- Dependency checks: e.g. `npm audit` for Node/TypeScript and your registry's advisory feed; a scheduled grouped-update job.
- Infrastructure analysis: e.g. a rule pack for your infrastructure-as-code tool, run on the rendered plan or templates.
- Branches scanned: e.g. every PR into `develop` and `main`.
- Pre-commit (optional): e.g. the same secret scanner as a local hook.
