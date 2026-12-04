# Example ADRs

Reference examples only. They are **never installed** into your repo. Each one is adapted and
shortened from a real ADR in a production SaaS codebase, keeping its best parts.
The concrete illustrations are invented and use one neutral example product, a scheduling and
billing system for small clinics, with TypeScript and plain SQL for code. Each file opens with a
short "What this example teaches" note.

They are numbered `E01`..`E07` so they can never collide with your own ADR numbers.

**Copy the shape, not the content.** Your stack, your rules and your incidents will differ. What
transfers is how each ADR states a decision, names its alternatives, and ends in `- RULE:` lines an
agent can check.

| File | Topic | What it teaches |
|---|---|---|
| [E01](E01-postgres-data-architecture.md) | Postgres data architecture | Turning schema discipline into checkable rules: one linear migration history, no auto-create, expand/contract, natural keys from the source system |
| [E02](E02-frontend-stack-and-chosen-tools.md) | Frontend stack + Chosen Tools | The "one tool per category" table agents check before adding a library, and how to scope a narrow exception |
| [E03](E03-logging-and-pii-scrubbing.md) | Logging and PII scrubbing | Allowlist over blocklist, scrub values not just field names, log exception structure instead of messages |
| [E04](E04-raw-data-audit-trail-then-pipeline.md) | Raw data first, then pipeline | Store raw inputs before transforming, re-run transforms from raw, dedup on content not filename |
| [E05](E05-third-party-api-ports-and-adapters.md) | Third-party API behind ports/adapters | Confining a vendor SDK to one directory, one canonical result type, contract tests on recorded fixtures, swappable adapters, one named exception |
| [E06](E06-resilience-and-rate-limiting.md) | Resilience and rate limiting | Classify errors before retrying, keep rate limits out of the circuit breaker, its own error kind for an exhausted quota, an injectable clock for timing tests |
| [E07](E07-no-fabrication-of-critical-facts.md) | No fabricated facts from coding agents | The agent-behavior ADR shape: no claim that tests passed, files exist or CI is green without evidence from a tool result; "not verified" otherwise; never invent names; retry limits then report; a regression check that the rule is both written and followed |

## How to use them

- When `/adr-create` drafts a new ADR for you, point it at the closest example for shape.
- When writing Agent Rules, compare yours against an example: each rule should be one line, start
  with `RULE:`, and be checkable by reading code or a diff.
- Do not cite these examples as decisions for your repo. If you agree with one, write your own ADR
  with your own context and alternatives.
