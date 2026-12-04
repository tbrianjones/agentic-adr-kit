---
id: S06
title: Docker-First Local Development
status: Starter
date: 2026-11-09
tags: [local-development, docker, containers, agents]
depends_on: [002]
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - The service list in the Stack profile (your app, database, any local cloud emulators).
> - The list of host operations allowed without asking.
> - Your rebuild triggers (which manifest and build files bake into images).
> - Whether you run parallel worktrees, and if so how test stacks are named.
> - Whether local data is disposable. This template declares it is (see The reset ladder). Confirm that is true for your repo; if anyone keeps local data they cannot regenerate, delete that declaration and agents will ask before deleting volumes.

# Context

AI coding agents run on the developer's machine with broad access to it. Left alone, they install packages globally, change system configuration, and run application code directly on the host. Every machine then drifts a little further from every other machine, and from the production build. "Works on my machine" becomes "works in that one agent session".

Production for most web apps is a container image. If local development also runs in containers built from the same files, the gap between the two shrinks to configuration, and an agent's work is limited to things that can be rebuilt from the repo.

Over time a local stack drifts out of shape. The database may lag behind the migrations, an old package may linger in a build cache, or a leftover container may still hold a port. Nursing it back to health by hand takes a while and leaves nothing useful for the next person. Deleting it and starting again is quicker, and it shows that a clean setup from the repo still works.

# Decision Drivers

- Agents must not pollute the host or install anything globally
- Local should mirror the production build (same images, same migration path)
- A new developer or a new agent session gets a working stack from one command
- Broken local state is fixed by rebuilding, never by hand-patching
- Fast iteration: code changes hot-reload without an image rebuild
- Local can run fully offline, with no cloud credentials

# Decision

All application code, tests and tooling run inside containers defined in the repo. The host runs only git, the container CLI, the editor, `gh` for PRs and CI status, and the kit's two standard-library check scripts. This ADR declares the local stack disposable, so when it misbehaves the fix is a reset, not a repair.

## What runs where

| Runs on the host | Runs in a container |
|---|---|
| `git` | Application servers (frontend, backend, workers) |
| Container CLI (`docker compose up/down/build/logs`) | Database and any cache or queue |
| Editor and IDE features | Migrations and seed scripts |
| `gh` for PRs and CI status | Test suites, linters, type checkers, one-off scripts |
| The kit's two standard-library check scripts (ADR numbering, docs freshness) | |
| Anything else only when the human asks for it | |

A tool that the project needs (a linter, a CLI for a vendor, a type checker) is added to an image or run with `docker run`, never installed on the host.

## Local configuration

- One compose file describes the services; a local-only override file holds dev-only settings (bind mounts for hot reload, dev commands, debug flags).
- Dev-only flags live in the override file, never in the app's own scripts or build config, so they cannot leak into CI or production.
- Locally, as a convenience, the backend container runs migrations on start, then seeds sample data if the database is empty, then starts the server. This is local-only: deployed environments run migrations as a separate task before rollout (S05).
- Secrets for local use live in a gitignored `.env` created from a committed `.env.example` with placeholder values.
- Cloud services the app needs (object storage, queues) use a local emulator container, so local works with no cloud credentials.

## When to rebuild versus restart

| Change | Action |
|---|---|
| Application code | Nothing (hot reload) |
| Runtime env var in `.env` | Restart the service |
| Dependency manifest or lockfile | Rebuild the image |
| A `Dockerfile` | Rebuild the image |
| Build-time env vars (baked into the bundle) | Rebuild the image |
| Compose files | Recreate the affected services |

## The reset ladder

**Declaration: local data in this repo is disposable.** Every piece of local data can be regenerated from the repo, seed scripts, or a fresh import. The adopter confirms this declaration when accepting this ADR; if it is removed, an agent asks the human before step 3.

1. Try the failing command once more, to rule out a one-off glitch.
2. Restart the containers.
3. Reset with `make reset`: it removes the containers together with their volumes and starts a clean stack (`docker compose down -v && docker compose up -d`).

With the declaration in place, resetting is the ordinary fix rather than the final resort. Do not hand-edit volumes, tables or files inside containers to revive a stack. A problem that survives a clean reset lives in the repo, so fix it there.

## Parallel worktrees (optional)

If developers or agents work in several git worktrees at once, give each worktree's test stack its own compose project name derived from the worktree path, and publish no host ports from test stacks, so many can run side by side without colliding. Sharing one container across parallel workers causes collisions that look like random test failures.

# Alternatives Considered

## Host-based development
- Pros: fastest startup, simplest debugging.
- Cons: agents scatter global installs across the machine, no two laptops stay alike, and what runs locally is not what ships.
- Why rejected: agent containment and parity matter more than a few seconds of startup.

## Cloud development environments
- Pros: identical for everyone, no local resource use.
- Cons: a cloud bill for each developer, lag on every action over the network, extra setup, and nothing works without credentials.
- Why rejected: too heavy for a small team; local containers are enough.

## IDE dev containers
- Pros: tight editor integration, still containerized.
- Cons: everyone is locked into one editor, and an agent working in a terminal is not held by it at all.
- Why rejected: agents work from the command line, and compose already gives the isolation.

# Consequences

**Positive:**
- Agents cannot pollute the host; their work is reproducible from the repo.
- New machines and new sessions start from one command.
- Broken state is a two-minute reset, not an afternoon of debugging.
- Local runs offline.

**Negative:**
- Two descriptions of the system to keep in step: compose for local, infrastructure code for the cloud.
- Local is close to production, not identical (no load balancer, emulated cloud services).
- Dependency changes need an image rebuild, slower than a host install.
- Bind mounts can be slow on some host operating systems.

# Agent Rules

- RULE: NEVER install packages, language runtimes or CLI tools on the host. Add them to an image or use `docker run`.
- RULE: NEVER run application code, tests or scripts on the host. Run them in the container that owns them.
- RULE: Host commands allowed without asking: `git`, the container CLI, the editor, `gh` for PRs and CI status, and the kit's two standard-library check scripts. Anything else on the host requires the human's explicit request.
- RULE: Rebuild the affected image after changing a dependency manifest, lockfile, Dockerfile or build-time env var.
- RULE: When the local stack misbehaves and this ADR declares local data disposable, reset it (`make reset`) before trying to repair anything. Without that declaration, ask the human before deleting any volume. Either way, never hand-edit volumes or tables to get it working.
- RULE: A stack that is still broken after a fresh reset is a repo bug. Fix the compose file, migration or seed script, not the running stack.
- RULE: Put dev-only flags in the local override file, never in package scripts or build config that CI and production also use.
- RULE: Read logs with `docker compose logs`, not by adding print statements.
- RULE: Never commit `.env`. Keep `.env.example` current with placeholder values whenever you add a variable.
- RULE: Local verification proves application behavior; it does not prove cloud infrastructure. Say so when you hand off.

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Services: e.g. `frontend` (Next.js dev server), `backend` (Node/TypeScript API with watch mode), `db` (Postgres), `storage` (an object-storage emulator for raw payout files and calendar sync payloads).
- Compose files: e.g. `docker-compose.yml` (services) + `docker-compose.override.yml` (local-only mounts and commands).
- Startup command: e.g. run migrations, then seed if empty, then start the server.
- Reset command: e.g. `make reset` wrapping `docker compose down -v && docker compose up -d`.
- Rebuild triggers: e.g. `package.json`, `package-lock.json`, `Dockerfile.*`, public build-time env vars baked into the frontend bundle.
- Host exceptions: e.g. `git`, `docker compose`, the editor, `gh`, `python3 scripts/check_adr_numbering.py`, `python3 scripts/check_docs_freshness.py`.
