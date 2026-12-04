---
name: skill-author
description: Writes a new Claude Code skill for this repo (.claude/skills/{name}/SKILL.md) using the documentation-system rules, the description formula, a decision gate, test scenarios written before the body, and a short review pass. Use when user mentions author a skill, write a skill, new skill, create a skill, skill-author, turn this into a skill, or add a workflow skill.
argument-hint: "[skill-topic]"
allowed-tools: Read, Glob, Grep, Write, Edit, Agent, AskUserQuestion
---

# Author a Skill

Source: core ADR-001 (Documentation System: the "Skill philosophy" section and its "**Skill format:**" block).

Writes one Claude Code skill for this repo. Editing an existing skill uses the same rules: read it end to end first, then change it. Run by the agent or the human whenever a new repeatable procedure appears (core ADR-002, "Who invokes which skill").

## When to Use

- A repeated, multi-step procedure keeps being re-explained to agents ("add a database table", "add a calendar sync provider", "reset a local stack that will not start")
- An ADR declares a skill in its `# Generated Skills` section and nobody has written it yet (the human's next `/docs-generate` run normally builds it; use this skill to write it now)
- The user asks for a skill by name

## Decision: does this need to be a skill at all

Answer all four in the thread before writing anything. Any "no" means STOP and put the content where it belongs.

1. **Is it a procedure?** Skills are for step-by-step workflows with a clear start, middle, and end. Rules, constraints, coding patterns, and file conventions are reference content and belong in the area `AGENTS.md`, which auto-loads when an agent enters that directory. Skill discovery is unreliable; agents often work without loading the relevant skill. Ambient rules must not depend on it.

   | Content type | Location | Example |
   |---|---|---|
   | Step-by-step workflow | Skill | "Add a database table" (6-step checklist) |
   | Recovery procedure | Skill | `recover-local-stack`: "Reset procedure for a local Docker stack that will not start. Use when user mentions stack won't start, reset local, broken containers." |
   | Coding patterns | Area `AGENTS.md` | Auth check code example |
   | Constraints and rules | Area `AGENTS.md` or ADR `- RULE:` lines | "Always filter by account_id" |
   | File conventions | Area `AGENTS.md` | Naming patterns, directory layout |

2. **Does a skill for this already exist?** Glob `.claude/skills/*/SKILL.md` and read the descriptions. Read the nearest neighbor end to end. Extending an existing skill beats a second one that overlaps it: an agent that loads the wrong one of two overlapping skills learns nothing about the other.
3. **Is the decision behind it recorded?** If the procedure encodes an architectural choice (which tool, which pattern, which boundary), that choice belongs in an ADR first (`/adr-create`). The skill then cites the ADR and the ADR lists the skill under `# Generated Skills`.
4. **Can an agent actually do every step?** Every command, script, file path, and tool the body names must exist in this repo now. A skill that tells an agent to run a script that does not exist fails silently: the agent improvises.

## Workflow

### 1. Gather the procedure

- Collect the real steps from where they live today: the conversation, a runbook, shell history, a past PR, the ADR.
- Verify every path and command with Glob/Grep/Read. Mark anything you could not verify and ask the user.
- Note the failure modes people actually hit. Those become the "Common Mistakes" table and are usually the most valuable part of the skill.

### 2. Name it

- Folder = frontmatter `name`, exactly. Lowercase kebab-case, action-oriented (verb-noun): `add-database-table`, `add-calendar-sync-provider`.
- ADR-generated skill: the ADR declares it as a `### /{verb-noun}` heading plus numbered steps; the folder is `{NNN}-{verb-noun}`, the ADR number added as a prefix (e.g. `### /add-database-table` in ADR-021 becomes `021-add-database-table/`). An ADR may declare several skills; generation creates one folder per declared `### /verb-noun`. The prefix means "generated from this ADR."
- Hand-authored skill with no ADR behind it: no numeric prefix. A skill with no ADR must not claim one. Hand-authored skills are equally legitimate and generation never touches them.

### 3. Write test scenarios before the body

Write at least three scenarios in the thread (or in your repo's evals location if it has one), each as given-state -> expected behavior:

- Two scenarios the skill must handle correctly (the normal path and the most common failure mode)
- **One routing scenario**: three phrasings a user would actually type that should trigger this skill, plus one near-neighbor request that should trigger a DIFFERENT skill

Then write the minimal body that satisfies them. A body written first produces scenarios that describe the body instead of testing it.

### 4. Write the description (it is the routing contract)

Claude scans descriptions at startup to decide which skill applies. The description is the only part of the skill guaranteed to be read. Formula:

```
{Workflow description in third person, 1-2 sentences}. Use when user mentions {comma-separated trigger keywords}.
```

- Use the words users actually type, including acronyms verbatim ("API", "PR", "ADR").
- Include the skill's own name and slash-command form as a trigger.
- At most one boundary clause ("Not for X; use Y") if a near neighbor is likely to be confused with it.
- No "this skill...", no marketing adjectives.

### 5. Write the body

Use this shape:

````markdown
---
name: {skill-name}
description: {formula from step 4}
---

# {Skill Title}

Source: [ADR-{id}: {title}](../../../docs/adr/{domain}/{file}.md)   (omit if hand-authored with no ADR)

## When to Use
{1-3 lines: when this workflow applies, and when it does not}

## Workflow

1. **{Step}**: {action}
   ```bash
   {exact command}
   ```
2. **{Step}**: {action}
3. ...

## Verification
{How to prove the workflow completed: a command and its expected output, a checklist}

## Common Mistakes
| Mistake | Instead |
|---|---|

## See Also
- Source ADR: [ADR-{id}](...)
- Related areas: {area AGENTS.md links}
````

Body rules:
- **Under ~500 lines.** Put long reference material (tables of codes, report field lists, rate cards) in a sibling file in the skill folder (e.g. `.claude/skills/{name}/reference.md`) and link it; it then costs context only when read.
- **Reference ADRs, never duplicate them.** If the step is "follow the rule," link the rule.
- **Exact commands, not descriptions of commands.** Show the code.
- **Quarantine anything dated.** API limits, prices, version numbers, and thresholds go in ONE clearly bounded section, each with an as-of date and source. A number buried mid-prose goes stale silently.
- **Hand outward-facing actions to a human.** Skills never perform outward-facing or irreversible actions (deploys, merges, messages, payments, deletions in shared systems). A procedure that needs one ends by handing that step to a human, with exactly what to do. A skill that drafts an action and never says who executes it is a skill that executes it.
- **Respect the repo's boundaries.** No step may tell an agent to do something root `AGENTS.md` "Never Do" forbids or "Ask First" gates without the ask.
- **No em-dashes in prose.** Plain, direct English; tables and bullets over paragraphs.

### 6. Review

Spawn up to three reviewers in parallel against the draft and the scenarios. Small skills can be self-reviewed against the same three questions.

| Reviewer | Question |
|---|---|
| **Practitioner** (a team-member agent for the area, e.g. data-pipeline or devops) | Is every step correct for this repo? Is anything stated as settled that is not? Is the human-approval line in the right place? |
| **Agent reader** | Reading as the agent that loads this mid-task: does it name a path, script, or command that does not exist? Does it contradict an ADR or AGENTS.md? Is the description a routing contract a request would actually hit? |
| **Editor** | Cut restated doctrine, hedging, and any paragraph that repeats the next one. Every line earns its place. |

Findings come back CRITICAL / MODERATE / MINOR. **Fix every CRITICAL and MODERATE.** Record any MINOR you decline, with the reason. Then re-walk the step-3 scenarios against the fixed body.

### 7. Register

- If an ADR owns the procedure, declare it in that ADR's `# Generated Skills` section as `### /{verb-noun}` plus its numbered steps (`/adr-update`), and name the folder `{NNN}-{verb-noun}`. From then on `/docs-generate` regenerates it from the ADR, so keep the ADR's steps as the source. Never declare a skill there for unbuilt future work: generation creates a folder for every name it finds, and you get empty phantom skills.
- If the skill is part of a lifecycle (plan, land, review), mention it where the neighbor skills hand off.
- Do not hand-maintain a skill index in `AGENTS.md`; skills are auto-discovered from frontmatter.

## Verification Checklist

- [ ] Decision gate answered: it is a procedure; no existing skill owns it; the decision behind it is in an ADR (or it has none); every step is runnable today
- [ ] Folder name equals frontmatter `name`; numeric prefix only if ADR-generated
- [ ] Description follows the formula and includes the words users type
- [ ] At least 3 scenarios written before the body was finished, including one routing scenario with a near neighbor that must NOT match
- [ ] Every path and command verified to exist
- [ ] Under ~500 lines; long reference data in a sibling file
- [ ] Dated figures in one bounded section with as-of dates
- [ ] Any irreversible or outward-facing step names the human who approves it
- [ ] Review run; all CRITICAL and MODERATE fixed; declined MINOR recorded
- [ ] Owning ADR's `# Generated Skills` updated, if any

## Common Mistakes

| Mistake | Instead |
|---|---|
| Putting rules and patterns in a skill | Rules go in area `AGENTS.md` or ADR `- RULE:` lines, which load without discovery |
| A vague description ("Helps with database stuff") | Formula: what it does, then "Use when user mentions..." with real trigger words |
| Two skills that half-overlap | Extend the existing one, or split cleanly with a boundary clause in each description |
| Writing the body from memory | Gather and verify the real steps first; unverified commands are guesses |
| Restating an ADR inside the skill | Link it; two copies drift |
| Declaring a skill in an ADR for work not built yet | Declare it when the skill is written |
| Numeric prefix on a hand-authored skill | The prefix means "generated from this ADR"; no ADR, no prefix |
| Panel findings noted, body unchanged | CRITICAL and MODERATE are fixes, not commentary |

## See Also

- core ADR-001: Documentation System (skill philosophy, format, naming, AGENTS.md vs skill)
- `/docs-generate`: generates skills declared in ADR `# Generated Skills` sections
- `/adr-create`, `/adr-update`: record the decision a skill encodes
