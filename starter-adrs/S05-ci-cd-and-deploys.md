---
id: S05
title: CI/CD and Deploys
status: Starter
date: 2026-11-09
tags: [ci-cd, deployment, release, infrastructure-as-code, migrations]
depends_on: [002]
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Your branch names and the environments each one deploys to.
> - Your CI system, workflow file names and the deploy phases your stack needs.
> - How migrations run in your deploy, and your rollback mechanism.
> - Any deploy window to avoid (e.g. scheduled batch jobs).

# Context

A deploy that depends on someone's laptop is a deploy nobody can audit or repeat. Manual console changes drift from code and are lost the next time infrastructure is rebuilt. Long-lived cloud keys stored in CI leak and need rotating.

Order matters inside a deploy. Nothing can run on a network or database that has not been created yet, and new code that reads a column the database does not have will crash. When every step happens at once, errors show up at the end, tangled together, and the cause is hard to find.

During any deploy there is a window where old code and new schema, or new code and old schema, run together. A breaking schema change in that window takes the app down.

The pipeline also needs its own guard rails. Choosing what to test by comparing with the last push misses work that never reached a running environment. The step that picks which suites to run can, when it breaks, quietly pick none. Logic that skips tests because some other workflow already ran them leans on details that change without warning.

# Decision Drivers

- Every deploy traceable to a commit and a CI run
- No manual changes to cloud resources; 100% infrastructure as code
- No long-lived cloud credentials in CI
- Fail fast, before expensive operations
- Schema changes never break the running version
- A human merges PRs into the integration branch and owns production; agents push feature branches and open PRs (core ADR-002)

# Decision

Deploy only from CI. Changes flow feature branch, integration branch (deploys to staging), production branch (deploys to production). Humans own the production branch and every production release.

## Promotion flow

```
feature/* --PR--> integration branch --auto deploy--> staging environment
integration --release PR (human)--> production branch --deploy--> production
```

- PRs run validation only: lint, tests, build, infrastructure synth or plan.
- Agents push feature branches and open PRs. A human merges PRs into the integration branch, and that merge deploys to staging.
- A release PR from integration to production is opened, reviewed and merged by a human. Code-owner review applies on the production branch.
- Merge commits only; no squash, no force push.

## CI authentication

CI assumes a cloud role through short-lived federated credentials (e.g. OIDC), scoped to this repository and environment. CI secrets hold only build-time public values; runtime secrets live in your cloud secret manager. After assuming credentials, a job verifies it is in the intended environment before doing anything.

## Phased deploy

1. **Infrastructure.** Apply the infrastructure code (network, database, image registry, service definitions) and build and push images tagged with the commit.
2. **Migrate.** Run schema migrations as a one-off task. If this step fails, the deploy stops and the services already running are left alone.
3. **Roll out.** Move the services to the new image and wait for that rollout to finish.

A deploy is done when the running service answers a version check with the new version.

## Schema safety

Every migration has to work with the code that is already running. A breaking change (dropping or renaming a column, or adding one that is required) is spread over several deploys: first add the new shape, then move all reads and writes onto it, and only in a later deploy delete the old one.

## Change detection and gating

- Compare against the commit that last deployed successfully. Comparing against the previous push drops anything a failed deploy never shipped.
- Flags per area choose which test suites run. If the step that sets those flags errors, every suite runs.
- Branch protection requires a single summary check that passes only when every job behind it passed. The jobs and shards themselves are not required one by one.
- When infrastructure looks unhealthy before a deploy starts, run the infrastructure step no matter what the diff says.
- Deploys to the same environment wait in line; a new one never cancels one that is in progress.
- Test the tree you deploy. To skip work that was already done, decide from the git checkout itself, for example by confirming the commit being deployed holds exactly the code that passed tests. Do not ask the CI provider's API about other workflow runs.

## Releases and rollback

- Release PRs carry a semantic version in the title; the release notes describe what changed for users.
- A one-click rollback workflow redeploys a previous image and holds rollbacks to the same verification bar.
- Production deploys are refused during a configured risk window, for example while the payment processor's daily payout file is loading.

# Alternatives Considered

## The cloud provider's own pipeline service
- Pros: native integration.
- Cons: one more system to configure and pay for, a process tied to a single vendor, and results that live somewhere other than the PR.
- Why rejected: the repo's CI already sees every PR.

## One monolithic deploy step
- Pros: simpler workflow.
- Cons: a problem surfaces only at the very end, with no hint of which part broke.
- Why rejected: phases fail early and point at the cause.

## Manual deploys from a laptop
- Pros: fast to start.
- Cons: nothing records who shipped what, two people running it get different results, and cloud keys end up on personal machines.
- Why rejected: deploys must be traceable and repeatable.

# Consequences

**Positive:**
- Full audit trail from commit to running version; no credential rotation burden in CI.
- Identical process for staging and production; staging proves every change first.
- Schema changes never take the app down mid-deploy.

**Negative:**
- Slower than pushing from a laptop.
- Expand-contract turns some schema changes into two or three deploys.

# Agent Rules

- RULE: Write every migration so the code currently running keeps working. Split a breaking change across deploys: add the new shape, move readers and writers, remove the old shape later
- RULE: Keep the step order: infrastructure, migrate, roll out. Outside local development, migrations run as their own task ahead of rollout and never in a container's start command (S06 allows start-time migrations locally only)
- RULE: Count a deploy as finished only when the running service reports the new version on a version check. General service health is not proof
- RULE: Find out why a deploy failed before running it again
- RULE: Compute change detection from the last commit that deployed successfully. If the step that classifies changes errors, run everything
- RULE: Put new checks in the parallel validation jobs and keep a single summary check as the only required status
- RULE: Code changes always run CI. Skip markers are only for commits that change docs alone, and never for a commit that touches docs/adr/, because the ADR numbering check has to run
- RULE: Define any new runtime environment variable in infrastructure code, with a test that checks it is set
- RULE: Only CI deploys to staging or production. No deploy starts from a developer's machine
- RULE: Cloud resources change only through infrastructure code merged by PR. Console edits are forbidden
- RULE: Agents do not merge PRs. A human merges into the integration branch, and production receives changes only through a release PR that a human owns
- RULE: CI gets short-lived federated credentials, never stored long-lived cloud keys, and confirms the target environment right after assuming them
- RULE: Build-time public values are the only secrets CI holds. Runtime secrets stay in the secret manager

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- CI: e.g. GitHub Actions; `ci.yml` (PR validation) and `deploy.yml` (deploy on merge).
- Branches: e.g. `feature/*` to `develop` (staging) to `main` (production); or `staging` and `main`.
- Infrastructure as code: e.g. Terraform, Pulumi or AWS CDK, with unit tests and a synth or plan check on every PR.
- Runtime: e.g. containers on a managed service; images in a registry tagged by commit.
- Migrations: e.g. your migration tool run as a one-off task before rollout.
- Rollback: e.g. a manual-dispatch workflow that redeploys a chosen image tag.
