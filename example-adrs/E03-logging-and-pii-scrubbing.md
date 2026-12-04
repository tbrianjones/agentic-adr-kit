---
id: E03
title: Structured Logging and PII Scrubbing
status: Accepted
date: 2026-11-09
tags: [logging, observability, pii, compliance]
---

> **What this example teaches**
> - How a legal obligation (privacy law covering who visits a clinic and how to reach them) becomes concrete logging rules.
> - Allowlist over blocklist: name the fields that are permitted in a log line and redact the rest, since a list of forbidden fields is never complete.
> - Why scrubbing must look at values, not only field names (the leak is usually inside an error string).
> - Why exception handlers log structure, not messages.
>
> Adapted and shortened from a production SaaS ADR.
> The examples use TypeScript and a JSON logger with a redaction hook; the same rules apply in
> any language with a structured logging library.

# Context

The app stores appointments and contact details for the people who visit each clinic. That a
named person booked at a clinic, and how to reach them, is sensitive personal data under privacy
law (health-privacy law such as HIPAA in the US, plus general privacy law elsewhere). Logs are
copied, retained and read far more widely than the database, so patient names, emails, phone
numbers and addresses must never reach them. The calendar provider, payment processor and SMS
provider add their own data-handling terms on top, but the law is the binding constraint. At the
same time, debugging needs rich, searchable logs.

The starting state: scattered `console.log` and `console.error` calls, no request correlation and no
consistent fields.

# Decision Drivers

- Never log patient PII or secrets, in any environment, at any level
- Logs must be machine-searchable (JSON) everywhere, including local
- Every log line in a request must be traceable to that request
- Developers adding a log line must not need to think about scrubbing; the pipeline does it
- Cost: high-volume success events must not flood paid log storage

# Decision

Use **structured JSON logging** with one logger factory and a **scrubber in the processor chain**
that runs before output. Every log line carries `timestamp`, `level`, `service`, `event`
and `correlation_id`.

```ts
import { logger } from "@/lib/log";
const log = logger("payout-import");   // module level, never inside a function

log.info("payout_file.import.ok", { source: src, rows: n, duration_ms: ms });   // named fields
```

## Never log / safe to log

| Never log | Safe to log |
|---|---|
| Card numbers, bank details, processor customer records | Invoice ids, payment ids, amounts and currency |
| Free-text booking notes and reminder message bodies | Reminder template id, channel, delivery status |
| Any error message text from the database, validators or a vendor SDK | Error type, stable error code, constraint or column name |
| Calendar event titles and attendee lists | Calendar event id, provider id, location id |
| Webhook signing secrets, OAuth tokens, API keys, cookies | Correlation id, route, HTTP status, duration in ms |
| Patient names, emails, phone numbers, home addresses | Patient id, appointment id, row counts |

## The scrubber

1. **Allowlist of field names** (`LOGGABLE_FIELDS`). Unlisted fields are redacted. Adding a log
   field means adding it to the allowlist first.
2. **Value patterns.** Checking keys is not sufficient, because sensitive text usually travels
   inside a harmless-sounding field such as `reason` or `upstream_body` (an SMS provider echoing
   the phone number it rejected, a vendor response that repeats an access token). Regexes run over
   every string value and catch recognizable shapes: email addresses, phone numbers, JWTs, the
   prefixes our vendors use for API keys. When a new kind of secret appears, it goes into the
   key-name list and into the value patterns together.
3. **A key-name list of sensitive names** (`email`, `phone`, `token`, ...) that is redacted even
   when a field is allowlisted, matched on whole name segments, not raw substring:
   `guardian_email` is redacted, `emailed_at` is not.
4. **A depth limit** when scrubbing nested payloads, so a deeply nested API response cannot make
   logging slow or blow the stack.

## Exceptions log structure, not values

- Exception handlers log the error's type and a stable error code (plus constraint, column and
  field-path names where they exist). They never log the raw message text.
- Database errors are logged without the values of bound parameters; the driver is configured
  so those values are not put into error strings in the first place.
- Free text (names, addresses, notes) is kept out of log calls where it originates. The scrubber
  is a backstop for mistakes; it is never the reason free text is safe to pass to a logger.

## Request context hygiene

Before doing anything else, the request middleware empties the per-request logging context. A
long-lived worker serves many requests over its life, and context left over from the previous one
would put its account and correlation ids on lines that belong to the current one.
The middleware keeps a correlation id sent by the client only when it is short and contains
nothing but printable characters; otherwise it generates a fresh one. A header value with a line
break in it could otherwise write a fake entry into the log.

## Raw files are stripped too

A field that is forbidden in logs is **forbidden in every other output too**. Fields the app does not need are dropped before
anything is written to raw storage (see E04), not only before it is logged. Patient identifiers
and free-text notes never appear in logs, analytics events or third-party calls; they are stored
only in the columns the data model designates for them.

# Alternatives Considered

## Plain stdlib logging / console

- Pros: no dependency
- Cons: output is free text, request ids must be passed by hand, and there is no single place to run a scrubber
- Why rejected: scrubbing must be impossible to forget, which needs a processor chain

## A hosted observability vendor

- Pros: excellent tracing and UI
- Cons: it costs more, and sending logs to another company means one more party that could see personal data if scrubbing ever misses
- Why rejected for now: the cloud provider's log service is sufficient

## Blocklist of forbidden fields

- Pros: easy to start
- Cons: a field nobody thought about gets logged in full until someone notices and adds it
- Why rejected: an allowlist fails safe

# Consequences

**Positive**
- A new log field is redacted by default until deliberately allowed
- Every error carries enough context to debug without reproducing it
- The compliance story is a single section an auditor can read

**Negative**
- Developers occasionally see `[REDACTED]` on a field they meant to log, until they allowlist it
- The allowlist and value patterns need maintenance as new fields and secret types appear

# Agent Rules

- RULE: NEVER log patient PII (names, addresses, emails, phones) at any level, in any environment. <!-- CRITICAL -->
- RULE: NEVER log secrets (passwords, tokens, API keys, session tokens). Any secret that turns up in a log is handled as a security incident.
- RULE: Use the project logger factory only. Never `console.log` or other raw console output in application code.
- RULE: Get the logger at module level and log with named fields and lower-case, dot-separated event names (`payout_file.import.ok`, not "Importing file").
- RULE: Before adding a new log field, add it to `LOGGABLE_FIELDS`. Unlisted fields are redacted.
- RULE: A new kind of secret or PII goes into the key-name list and the value patterns in the same change.
- RULE: Exception handlers log the error type and a stable error code (plus constraint, column and field-path names), never the raw message text.
- RULE: Database errors are logged without bound parameter values.
- RULE: Free text is never passed to a logger on the assumption that the scrubber will clean it. Keep it out where it originates.
- RULE: Request middleware clears bound log context as its first statement.
- RULE: Long operations log `{entity}.{action}.start`, then `{entity}.{action}.ok` or `{entity}.{action}.fail`, with `duration_ms` (for example `booking.create.start`, `booking.create.ok`, `booking.create.fail`). Error logs include the operation name and correlation id.
- RULE: High-volume success events (per-file uploads) log at DEBUG.
- RULE: Patient identifiers and free-text notes never appear in logs, analytics events or third-party calls; they are stored only in the columns the data model designates.
