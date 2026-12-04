---
id: S04
title: Testing Strategy and Execution
status: Starter
date: 2026-11-09
tags: [testing, ci, quality, test-pyramid, local-dev]
depends_on: [002]
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Your test runners, test directories and the command names (e.g. Make targets or npm scripts).
> - Your risk-first areas (auth, account boundaries, money, third-party data contracts such as calendar and payment payloads).
> - The tiers you actually have, and how related tests are selected.
> - The command table location (the Testing Protocol section of root `AGENTS.md`, defined by the AGENTS.root template).

# Context

Two problems decide whether tests help or hurt in an agent-driven repo: what to test, and where and how tests run.

What to test: coverage everywhere at once is not affordable early, and tests written against immature code get rewritten constantly. Shipping without tests is worse. The answer is to invest by risk, starting with the boundaries where a bug is a security or data-integrity incident.

Where tests run: agents working at the same time against one shared dev container and database interfere with each other, long runs can exceed the agent tool's command time limit, and a run that was cut off can be mistaken for one that passed. A full local run is also mostly wasted effort: a change usually breaks tests that exercise the files it touched, so running those tests catches most failures at a small fraction of the cost.

So the model is: risk-first test investment, deterministic tests, a light local gate on related tests in a disposable isolated stack, and CI as the full gate.

# Decision Drivers

- Highest-risk code (auth, account boundaries, money, external data contracts) is tested first
- Tests are deterministic: same input, same result, on any machine
- Agents running at the same time cannot touch each other's data, because the setup makes it impossible rather than relying on discipline
- Every required local step finishes well inside the agent tool's command time limit
- Quick checks that need no database report problems within seconds, before a long CI run even starts
- Rules about running tests live in one place, not in dozens of documents

# Decision

Test by risk along a test pyramid; keep tests deterministic; run a light gate locally against an isolated disposable stack; run the full suite in CI on every PR.

## The pyramid

| Layer | Share | What it proves |
|---|---|---|
| Unit | Most | Availability rules (opening hours, buffers, double-booking checks), fee and partial-refund math, payload parsers |
| Integration | Some | Database constraints and permissions, API routes, webhook handlers for calendar, payment and delivery events, adapter contracts |
| End-to-end | Few | A booking end to end (slot chosen, payment taken, reminder scheduled, calendar updated) over real services in containers |

## Risk-first rules

- **Route registry.** Every route appears in exactly one list: protected or public (with a reason). An auto-discovery test fails on any mounted route missing from all lists. When it fails, the fix is to add the route to a list; weakening the test is never the fix.
- **Account boundaries.** If your app has accounts or tenants, make a record under one clinic account, then confirm that a second account trying to read, update or delete it receives 404 Not Found, never 403 Forbidden, so the record's existence stays hidden. Tests connect with the same database privileges the app has, not as an admin, or permission checks are never exercised.
- **Response contracts.** Every endpoint declaring a response schema has a test that it returns a valid response, catching schema validation errors before users do.
- **Adapter contracts.** Each webhook handler and payload mapper is tested against precisely the payload its adapter emits, which makes a calendar or payment API change fail in CI instead of in production.
- **Fixtures through the real parser.** When a fixture or writer produces input for a parser, the test runs that input through the parser's normalization; it never checks it against a schema someone typed out by hand.
- **Real database, not mocks**, for anything that depends on database behavior (constraints, indexes, permissions).

## Determinism

- Inject the clock. Never `sleep` to make a test pass.
- No real network calls; third-party APIs are faked at the adapter boundary.
- Fixed seeds for anything random; no dependence on test order.
- Each test cleans up its own data (fixture setup, yield, teardown).

## Where tests run

- **An isolated test stack per worktree**: a separate database and set of containers that expose nothing on the host machine. The stack's name is computed from the worktree's path, so a later session in the same worktree finds and reuses the existing stack rather than starting another one.
- **Disposable.** A test stack holds only test data. When one misbehaves, reset it (tear down with volumes, bring up fresh). Never hand-patch volumes or tables.
- **Guarded.** The harness connects only to a database whose name marks it as a test database (for example one ending in `_test`), which keeps every suite away from the dev database. Test databases exist before the runner starts; no test creates one.
- **One entry point.** A wrapper runs commands in the test stack and exits with its own documented code (e.g. 69, never 0 or 1) when the stack is down. "Stack not running" is never read as a pass.

## Tiers, defined by property

| Tier | Property |
|---|---|
| static | Reads code and docs only and never touches the database; each test takes under a second (registry parity, doc sync, import direction) |
| parallel | The bulk of the suite: tests that can run side by side because none of them changes state shared by the whole process |
| serial | Tests that do change process-wide state, so they run one at a time; keep this tier small and give it a time limit |
| e2e | Runs complete user flows against real services in containers |

Markers pin the tier; a test enforces the property. A tier-union test asserts that the tiers together equal the full collection, so tiering can never drop tests.

## Who runs what (per core ADR-002)

- **Builder agents:** the static tier and related tests for the files they touched, in their own stack.
- **Orchestrator, before every push:** lint on touched files, the migration tool's consistency check if a migration was added (no conflicting or out-of-order migrations), related tests for every touched file, and after a CI failure the failed test ids. It prints one line, e.g. `pre-push gate: lint ok | migrations ok | related 42 passed`.
- **CI:** the full suites, end-to-end tier and production build, on every PR.

The related-test resolver turns changed files into test paths and always selects at least one test: a file with no mapping uses the closest enclosing suite, and changes to registries or agent rules also bring in the static tier.

Anything expected to run longer than a few minutes runs in the background with a log file. If a timeout stops a run, its exit code reports the signal, not the tests. Check the log to see how far it got before deciding anything, and never just start it again.

# Alternatives Considered

## Comprehensive suite first
- Pros: high confidence early.
- Cons: slows iteration; tests churn as architecture changes.
- Why rejected: risk-first coverage gets most of the value.

## End-to-end only
- Pros: tests real flows.
- Cons: slow, flaky, hard to debug.
- Why rejected: unit and integration tests give faster, clearer feedback.

## Full suite locally before every push
- Pros: catches everything before CI.
- Cons: exceeds tool timeouts, exhausts laptops, collides across agents.
- Why rejected: related tests catch what actually fails; CI owns the rest.

# Consequences

**Positive:**
- Agents working side by side have separate databases and containers, so one cannot disturb another.
- Quick checks surface mistakes almost at once, and related-test selection gives agents a cheap, trustworthy option between testing one file and testing everything.

**Negative:**
- Each active worktree's extra set of containers uses memory, so a laptop should run only one test stack at a time.
- Starting the test stack becomes a required first step, and the serial tier needs watching so it stays small.

# Agent Rules

- RULE: Test new auth, account-boundary, billing and external-contract code in the same change; untested boundary code is not merged
- RULE: Register every new route in the protected or public route list; a public route carries a reason
- RULE: Account-isolation tests assert 404 across accounts and connect with the app's own privileges, never an admin role
- RULE: NEVER mock the database for behavior that depends on the database
- RULE: NEVER use `sleep` to make a test pass; inject a fake clock. No real network calls in tests
- RULE: Run tests only in this worktree's isolated test stack through the wrapper; never against the dev stack
- RULE: A distinct "stack not running" exit code means start the stack, not a pass or a failure
- RULE: Test stacks hold only test data and are disposable; reset instead of repairing
- RULE: Builders run only the static tier and related tests. The orchestrator runs the light pre-push gate before every push and prints its one-line result
- RULE: Full suites, e2e and the production build are CI-only
- RULE: Background any run expected to exceed a few minutes; a killed run is read, not relaunched
- RULE: Every marker is registered; the tier-union test must stay green
- RULE: The command table lives in root `AGENTS.md` Testing Protocol only; other docs reference it by name

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Backend tests: e.g. Vitest or Jest (Node/TypeScript), or pytest (Python), in `tests/` or `backend/tests/`.
- Frontend tests: e.g. Vitest + Testing Library; selection via `vitest related`.
- Browser e2e: e.g. Playwright in `e2e/`, CI-only.
- Test stack: e.g. `docker-compose.test.yml` with Postgres, started by `make test-env`.
- Commands: e.g. `make test-env`, `make test-static`, `make test-changed PATHS="..."`, `make test-env-stop`.
- Migration check: e.g. your migration tool's status or validate command (no conflicting, missing or out-of-order migrations).
