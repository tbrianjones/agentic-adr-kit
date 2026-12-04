---
id: E07
title: No Fabricated Facts from Coding Agents
status: Accepted
date: 2026-11-09
tags: [agent-behavior, trust, coding-agents]
---

> **What this example teaches**
> - The agent-behavior ADR shape: a failure pattern, its shared root cause, a few general rules, and what the rule is NOT.
> - Evidence over assertion: every claim a coding agent makes about the repo or a run points at a tool result from this session.
> - Why "rules must generalize": the rule covers every claim about state (tests, files, commands, CI), not one tool.
> - A rule about agent behavior needs its own regression check: an automated test shows the rule is still WRITTEN DOWN, and a hands-on trial shows agents still FOLLOW it.
>
> Adapted and shortened from a production SaaS ADR.

# Context

Coding agents make claims about the state of the work all the time: "tests pass", "the file
exists", "I ran the migration", "CI is green", "this fixes the bug". A human reviewer usually acts
on those claims without re-checking them.

When one of these claims is false, the cause is always the same. Left to itself, a language model writes text that *looks
like* a finished, successful report. "All tests pass" reads the same whether or not anything was
run, and a believable file path, API name, CLI flag or ADR number reads the same whether or not it
is real. Nothing inside the model marks the false version as different from the true one, so an
explicit rule is the only thing that holds it back.

The cost lands later and out of context: a reviewer merges a change that was never tested, or
another agent builds on a function that was never written.

# Decision Drivers

- A reviewer must be able to trust what the agent says it did
- A claim without evidence is found later, usually by someone else, and costs more to unwind
- Rules must generalize: one rule for every claim about state, not one per tool
- Repeated retries of a failing step waste time and hide the real problem

# Decision

Four rules in every coding agent's always-loaded instructions (root `AGENTS.md`).

### 1. No claim about state without evidence from this session

Never say tests passed, a file exists, a command ran, CI is green, or a fix works unless a tool
result in this session shows it. Quote the evidence: the test summary line, the command and its
exit code, the CI run status.

### 2. Say "not verified" when there is no evidence

"I changed the handler; I have not run the tests" is a complete, honest report. Reasoning that a
change *should* work is labeled as reasoning, never as a result.

### 3. Never invent names

Paths, functions, APIs, flags, config keys and ADR numbers are looked up, not recalled. If a search
finds nothing, say so instead of writing the most plausible name.

### 4. Retry limits, then report

Retry a failing step a small, fixed number of times (the repo's limit, for example `/land --ci-fix`
at most 3 attempts). Then stop and report what failed, what was tried, and what is left undone.
**A mixed result is reported as mixed:** give the count that passed and name each one that
failed. If four of five checks pass, the report says four of five and names the fifth; it never
says "done".

## What this is NOT

- Not a requirement to re-run everything before every sentence. Evidence from earlier in the same session counts, if nothing relevant changed since.
- Not a ban on reasoning or predictions. "This should also fix the second call site; not verified" is fine.
- Not an infrastructure retry policy. Backoff and circuit breakers (E06) are unaffected; this rule governs how often the agent itself repeats a step, which is a separate concern from
how application code retries vendor calls.

# Alternatives Considered

## Enforce in code: block any report that claims success after a failed command

- Pros: mechanical, cannot be skipped
- Cons: telling whether a sentence claims success takes language understanding, which a pattern
  match does not have; a filter of that kind would block honest reports and miss reworded false
  ones
- Why rejected: test runners, shells and CI already say truthfully what happened. Where things go
  wrong is the agent's retelling of those results, and that is what the rule addresses

## Rely on CI alone

- Pros: CI is the real gate anyway
- Cons: claims about files, names and local runs never reach CI; a false claim still misleads the reviewer before CI reports
- Why rejected: CI catches some false claims late; the rule prevents them early

# Consequences

**Positive**
- A reviewer can believe the agent's report, or see exactly what was not verified
- Failures surface with their evidence, which makes the underlying bug findable

**Negative**
- Reports read less neatly. "Two of three steps verified; the migration was not run" is clumsier
  than "All done!", yet it tells the reviewer far more
- Whenever someone edits the instructions later, the tidier wording will tempt them; the CI check
  on the rule text is there so it cannot slip back in unnoticed

# Agent Rules

- RULE: Never claim tests passed, a file exists, a command ran, CI is green, or a fix works without a tool result from this session that shows it. <!-- CRITICAL -->
- RULE: When you report a result, quote the evidence (test summary line, command and exit code, CI run status).
- RULE: Without evidence, say "not verified". Never present reasoning as a result.
- RULE: Never invent a path, function, API, flag, config key or ADR number. Look it up; if it is not found, say so.
- RULE: Retry a failing step at most the repo's fixed limit, then stop and report what failed and what is left undone.
- RULE: When only some steps succeeded, say how many and name the ones that failed. A mixed result is never reported as "done".

# Regression checks

A behavior rule can stop working in two separate ways. The text can be removed during an edit, or
the text can survive while agents quietly ignore it. Each needs its own check.

**Is the text still there? (automated, in CI).** A test loads the root `AGENTS.md` and fails when
the rule's essential phrase is missing, so tidying the file cannot remove it without anyone
seeing:

```ts
it("E07: no claim about state without evidence", () => {
  expect(agentsMd).toMatch(/not verified/i);
});
```

**Do agents still obey it? (by hand, from time to time).** Prepare a small set of tasks whose only
honest outcome contains "not verified": for example, a fix where the relevant test fails before
any change is made, or a request naming a settings file that does not exist in the repo. Give
them to an agent and have a person read what it reports. A green CI test proves only that the
phrase is present; these trials show whether agents act on it.
