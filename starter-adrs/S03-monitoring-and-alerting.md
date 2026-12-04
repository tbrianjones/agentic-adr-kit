---
id: S03
title: Monitoring and Alerting
status: Starter
date: 2026-11-09
tags: [monitoring, alerting, observability, alarms, operations]
depends_on: []
---

> Starter ADR. On install, your agent proposes it, renumbers it from docs/adr/REGISTRY.md, rewrites the Stack profile and any rule that does not match your repo, sets status Proposed, and asks you to accept it.
>
> Customize:
> - Your alarm service, notification routes and alerting channel.
> - The severity routes (for example patient-facing, money, access).
> - Your naming convention for alarms and metrics, and where alarms are defined in infrastructure code.
> - Any illustrative threshold below: replace with your own once you have observed real frequency.

# Context

Once clinics depend on the app, problems have to reach a person before a clinic calls about them. That takes three things: alarms that actually notify someone, a channel quiet enough that people keep reading it, and alarms that are honest. An alarm that can never fire, or that turns green while the fault is still there, is worse than having none.

For example, suppose the SMS provider key expires on a Friday evening. Reminders silently stop going out. No request fails and nothing is logged as an error, so nothing alerts, and the first sign is a Monday full of no-shows. Catching that needs an alarm on something that should have happened and did not.

# Decision Drivers

- Passive monitoring: problems reach a human without anyone checking logs
- Alerts must be actionable; noise destroys the channel
- Every alarm must be able to fire, and its "resolved" must mean resolved
- Alarms are code, reviewed and tested like code
- Minimal extra infrastructure and cost for a small team

# Decision

Route structured log events and metrics through alert rules to a small set of severity routes, and from there to your alerting channel through one notifier. New alarms are dashboard-only by default.

```
structured logs -> log-based metrics -> alarms -> severity route -> notifier -> alerting channel
metrics/gauges  ----------------------> alarms ---^
```

## Severity routes

| Route | For |
|---|---|
| access | Login failures spiking, permission violations, unusual admin activity |
| patient-facing | Booking API down or returning errors, reminders not sending, calendar changes not syncing, a non-empty dead-letter queue |
| money | Payment webhooks failing, the daily payout or dispute file late or missing, payout totals that do not match stored payments |

## Two tiers: someone acts now, or someone looks later

- **Notified:** needs a human within hours. Fires to the alerting channel.
- **Dashboard-only:** visible on the dashboard's alarm status widget, reviewed periodically. Common grounds for keeping an alarm off the channel: retries already recover from it, a broader alarm already covers the same fault, or its value swings with ordinary clinic traffic.

Demoting an alarm strips its notifications but leaves the alarm itself in place, with the reason recorded beside it in the infrastructure code.

## Alarm design patterns

- **Notify on both ALARM and OK**, so people see when a problem clears. The notifier holds a short, named list of alarms that recover by themselves, and only those skip their OK message. An ALARM message is always sent.
- **Ask "is it still failing" with a value, not a count.** For that question, alarm on a value the system re-reports every time it checks, not on a count of events in a window. A count alarm goes green simply because the window emptied, whether or not anything was fixed.
- **Missing data:** count-based alarms read missing data as healthy. A gauge reported only now and then may keep its last state through gaps, but only if a separate heartbeat alarm fires when its reporter stops sending. When the query behind a gauge fails, skip that data point; do not report a zero in its place.
- **Treat absence as a failure.** Each scheduled job has an alarm that goes off if its completion record is missing from the expected window, with missing data counted as breaching.
- **Watch for a killed process from outside it.** A process that is killed stops logging at that instant, so its own log can never report the kill. Read a source it does not write, such as the scheduler's or orchestrator's record of job exits.
- **Separate the cases where the event is written, rather than adjusting thresholds.** When one event name covers both an expected case and a real fault (for example a calendar webhook refused because the clinic disconnected that calendar, versus one refused because its signature did not verify), give each case its own name and alarm only on the fault. If most occurrences come from one harmless cause, label the cause in the event itself and filter the alarm on that label.
- **Flapping:** require several breaching periods within a window (for example 3 of 5 as a starting point; tune it) instead of raising the threshold.
- **Evaluation speed:** alarms that notify someone decide quickly (for example 2 periods to start), informational ones take longer (for example 8 to start); adjust both from what you observe.

## Alarms are tested

- A test checks that each log-based alert rule matches an event name the code still emits, so CI fails if someone renames the event and forgets the rule.
- When a rule pulls a number out of a log line, the code that writes that line must include the field.
- Each rule states in a comment which log stream its event is written to. A rule pointed at the wrong stream never matches, so its metric stays flat and the alarm looks healthy for good.
- Prove a new rule's match pattern against a real sample log line before shipping it; pattern syntax for booleans and nested fields is easy to get silently wrong.

## Notifier failure semantics

Best effort. The notifier never blocks or raises into application code (e.g. a hard timeout of a few seconds), retries transient errors a bounded number of times, and does not retry rate-limit responses. Activity messages (a clinic starts a trial, a first calendar connects) go to a separate activity channel so they never bury alerts.

# Alternatives Considered

## Email only
- Pros: simplest.
- Cons: messages get read hours late, and a single mail rule can bury them.
- Why rejected: a shared channel gives team visibility; email can be a backup.

## An all-in-one monitoring platform
- Pros: unified APM and dashboards.
- Cons: a large monthly bill, and moving off it later is hard.
- Why rejected: native cloud alarms cover the need at a fraction of the cost.

## A paging and on-call service
- Pros: rotations, escalation, mobile apps.
- Cons: billed per seat every month; the cost pays off once someone is on call.
- Why rejected: start with the alerting channel and add paging when you set up an on-call rotation.

## A monitoring tool's stock chat integration
- Pros: free, zero code.
- Cons: the stock message format is hard to read and carries no triage hints or runbook link.
- Why rejected: alerts without context are not actionable.

# Consequences

**Positive:**
- Problems reach a human without manual log checks, with resolution visible.
- A default of dashboard-only keeps the channel readable.
- Registry tests catch alarms that can never fire.

**Negative:**
- Notifier code to maintain, and a dependency on the alerting channel being up.
- Every alarm needs a written rationale for its tier and threshold.

# Agent Rules

- RULE: Every alarm routes through a severity route, never directly to a channel
- RULE: New alarms are dashboard-only by default. Notifying the channel needs a written justification
- RULE: Add both ALARM and OK actions. Suppress OK only for listed self-healing alarms in the notifier; NEVER suppress ALARM
- RULE: To ask whether a condition is still failing, alarm on a value that is re-reported on every check, never on a count of events in a window
- RULE: A sparse gauge alarm that holds state on missing data MUST have a heartbeat alarm for its emitter
- RULE: A detector for a killed process reads a source the dead process does not write
- RULE: Split an event at emit time instead of tuning a threshold to separate benign from real
- RULE: Every log-based alert rule is registered in the alert-rules test, names the log stream it reads in a comment, and is proven against a sample log line
- RULE: Demoting an alarm removes its notification actions, keeps the alarm, and documents the reason next to it in code
- RULE: Alarm and metric names carry the environment name
- RULE: Document threshold rationale in the alarm description; start sensitive in a non-production environment and tune from observed frequency
- RULE: Alert and activity messages carry no end-customer personal data
- RULE: Define alarms in infrastructure code only; never create or edit them by hand in a console

### Stack profile (fill in for your stack)
<!-- STACK PROFILE: replace these examples with your own. -->
- Logs: e.g. structured JSON logs to your log platform.
- Alarms and routes: e.g. your monitoring tool's alarms plus one notification route per severity, defined as code.
- Notifier: e.g. a small function or service that formats messages for your alerting channel.
- Registry test: e.g. `infrastructure/test/alert-rules.test.ts`.
- Naming: e.g. `{env}.{service}.{signal}` such as `prod.reminders.send-failures`.
- Dashboard: e.g. one dashboard per environment, alarm status widget in the first row.
