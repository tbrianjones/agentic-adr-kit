---
id: E06
title: Resilience, Retry and Rate Limiting
status: Accepted
date: 2026-11-09
tags: [resilience, retry, circuit-breaker, rate-limiting, testing]
---

> **What this example teaches**
> - Classify errors before retrying them: transient, rate limit, quota exhausted, permanent. Each gets a different response.
> - Why rate limits are excluded from the circuit breaker (they are pacing feedback, not a broken dependency).
> - An injectable clock, so timing code is tested deterministically with no real sleeps.
> - "One retry loop per layer": nested retries multiply into minutes of hammering.
>
> Adapted and shortened from a production SaaS ADR.
> The examples use TypeScript; the same rules apply in Python or any language with a retry and circuit-breaker library.
> All numbers below are illustrative. Use your vendor's published limits.

# Context

Webhook handlers and scheduled reconciliation jobs make many calls to external APIs. Those calls
fail in four distinct ways:

| Failure | What it looks like | What the code does |
|---|---|---|
| Permanent | 400, 401, 403, 404, a rejected request body | Give up at once and report it; a retry cannot help |
| Rate limited | HTTP 429, often with `Retry-After` | Back off, send more slowly, and leave the circuit breaker alone |
| Allowance used up | The vendor says no more calls of this kind until a reset time | No retries; the job is rescheduled for the reset time |
| Transient | HTTP 500 or 503, a timeout, a dropped connection | Retry with backoff |

Treating them alike causes real bugs: rate-limit errors open the circuit breaker and kill the rest
of a run; a retry wrapped around a whole pagination loop re-fetches every good page to recover one.

# Decision Drivers

- Someone writing an adapter adds a single decorator and gets retry, breaker and pacing; nobody hand-writes a retry loop
- Failure state is isolated per account and per vendor capability
- Retries must not synchronize into a thundering herd
- Timing logic must be unit-testable without wall-clock sleeps

# Decision

## Three layers, composed in one decorator

1. **Exponential backoff with full jitter**, with a cap on tries and on total time. A classifier
   decides what is retryable; unclassified exceptions default to non-retryable. `Retry-After` is
   honored.
2. **Circuit breaker per `{account}:{circuitName}`** (open after N consecutive failures,
   half-open after a cool-down). Rate-limit responses are in its **exclude** list and never count
   toward opening it. A `404 Not Found` or `410 Gone` for one resource (an event that was deleted,
   say) is also excluded: the vendor is working and has told us something about that resource, so
   it is not a provider outage.
3. **Pacing.** Requests wait for capacity (a token bucket or similar) instead of sleeping a fixed
   amount.

A 429 says "slow down"; a used-up daily allowance says "not again until tomorrow". Retrying the
second kind only burns the backoff budget, so the adapter reports it as a separate error kind,
`QuotaExhaustedError`, carrying the time the allowance resets. The breaker ignores that kind, and
the scheduler puts the job back in the queue for that time. For example, a payment processor may
allow only a fixed number of dispute-file downloads per account per day.

```ts
class SdkCalendarAdapter extends CalendarPort {   // CalendarPort from E05; circuitName = "calendar"
  constructor(private readonly accountId: string) {
    super();
  }

  // One request, so the whole method is the unit of retry.
  @resilient({ account: (self: SdkCalendarAdapter) => self.accountId })
  async getFreeBusy(calendarId: string, window: TimeWindow): Promise<BusyBlock[]> { /* ... */ }

  // Paged: not decorated. The loop calls a decorated single-page helper instead.
  async readChanges(calendarId: string, window: TimeWindow): Promise<SyncBatch<CalendarChange>> { /* ... */ }
}
```

Paginated methods apply the retry **per page inside the loop**, so a retry re-fetches one page.

## One retry loop per layer

| Layer | Never retried | Where the single retry lives |
|---|---|---|
| Object storage | Access denied, bucket does not exist | A backoff around each storage call |
| Vendor APIs | 400, 401, 403, 404 | The decorator on the adapter method |
| Database | Constraint violations, missing table or column, permission denied | One shared retry helper used by the code that writes |

When the app wraps a client library in its own retry, switch off the library's built-in retries,
or the two multiply.
All retry constants live in one policy module.

## Injectable clock

Anything that waits or measures time takes a clock:

```ts
const limiter = new TokenBucket({ capacity: 10, refillPerSecond: 1, clock: systemClock }); // manualClock() in tests
await limiter.acquire();
```

Tests advance a fake clock and assert behavior in milliseconds, with no real sleeps.

# Alternatives Considered

## Per-endpoint inline retry

- Pros: precise control
- Cons: each call site picks its own attempt counts and delays, and some leave out the breaker
- Why rejected: code written this way behaves differently on every endpoint

## A global (not per-account) circuit breaker

- Pros: simpler
- Cons: if one clinic's credentials or calendar break, every other clinic's calls are refused too
- Why rejected: isolation matters even with a handful of accounts

## Fixed delay between all requests

- Pros: trivial
- Cons: throws away any burst the vendor allows; slow runs
- Why rejected: capacity-based pacing uses the burst and still respects the limit

# Consequences

**Positive**
- One decorator gives an adapter full resilience
- Throttles no longer cascade into failed runs
- Timing tests run in milliseconds with a fake clock

**Negative**
- Breakers and limiters held at module level have to be recreated for every test
- The classifier reads vendor error formats, so an SDK upgrade can mean classifier changes

# Agent Rules

- RULE: New exception types are classified in the error classifier. Unclassified means non-retryable.
- RULE: Rate-limit responses never count toward opening the circuit breaker. <!-- CRITICAL -->
- RULE: A not-found or gone answer about one resource (`404`, `410`) is not a provider outage and never counts toward opening the circuit breaker.
- RULE: A used-up quota allowance is raised as `QuotaExhaustedError` with its reset time and requeued by the scheduler for that time, never retried by the backoff layer.
- RULE: Paginated adapters retry per page inside the loop; never decorate the outer loop.
- RULE: Each layer owns exactly one retry loop. Never nest retries; disable library built-in retries where the app retries.
- RULE: Retry constants come from the shared policy module, never inline literals.
- RULE: Adapters and jobs pace requests by waiting on the rate limiter, not by calling `sleep()` with a fixed delay.
- RULE: Tests inject a fake clock and fresh limiter/breaker instances; never real sleeps, never the global singletons.
