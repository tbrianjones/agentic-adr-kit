---
name: plan-capture
description: Updates the plan of record (docs/developer/{slug}/active/) with what was actually built (decisions, deviations, ADR changes, Landing Criteria results) and moves it to archived/, keeping Deliberate ADR Overrides and Landing Criteria. Run by the executing agent as step 7 of the Post-Development Checklist; the human may also run it after ideation to save decisions before building (stays in active/). Prints the Plan line for the commit message. Use when user mentions capture plan, feature plan, capture discussion, document feature, write up plan, archive plan, plan-capture, or planning document.
argument-hint: "[feature-name]"
allowed-tools: Read, Glob, Grep, Edit, Write, AskUserQuestion, Agent, Bash(git status *), Bash(git log *), Bash(git diff *), Bash(git branch --show-current), Bash(git config user.name)
---

# Plan: Capture

Source: core ADR-004 (Plan Lifecycle) and core ADR-001 (Documentation System: docs folder structure, naming, developer slug).

Record what was decided and what was built in the ONE plan document for this feature. There is no second "feature plan" file: `/plan-capture` updates the plan of record and archives it. The result serves human stakeholders and the next agent that maintains the feature.

**Usage contexts:**
- **Primary: post-development.** Run by the executing agent as step 7 of the Post-Development Checklist. Updates the plan and moves it to `archived/`.
- **Secondary: post-ideation.** Run by the human at the end of an ideation session to save decisions before building. The plan stays in `active/`.

For Socratic ideation and development planning, use `/plan-ideate` instead.

## Process

### 1. Gather Topic

Use `$ARGUMENTS` as the feature name. If missing, use the branch name, or ask the user.

### 2. Resolve the Developer Slug

Per core ADR-001:

1. Read the "Developer Identity" table in root `AGENTS.md`.
2. Match `git config user.name` against it. A match gives the slug.
3. No table, no match, or an empty name: ASK the human via `AskUserQuestion` for the slug, and offer to add the row to the table. Never guess silently.

Store as `{slug}`. Never hard-code a slug.

### 3. Find the Plan

Look in this order (core ADR-004, "Finding the plan") and name the file you used:

1. `docs/developer/{slug}/active/`: the newest `YYYYMMDD-{topic}-plan.md` matching the branch or topic. Then `docs/developer/*/active/`, then `docs/developer/{slug}/archived/` for a plan already captured.
2. `.claude/plans/`, then `~/.claude/plans/` (Claude Code's plan-mode default).

`~/.claude/plans/` is shared by every project on the machine: before using a file from it, show the human its path and first heading and get a yes, and never copy one into the repo without that yes. Repo locations need no confirmation.

If the plan came from a fallback location, copy it to `docs/developer/{slug}/active/YYYYMMDD-{topic-kebab}-plan.md` first and work on that copy.

If **no plan exists anywhere**, say so loudly ("No plan of record found for this work"). Then build one from the conversation using the canonical template `docs/templates/plan.md` (fallback: the kit's `templates/plan.md`), asking about gaps (step 7). Never invent a plan silently.

### 4. Detect Usage Context

1. Check the conversation for evidence of implementation work: code edits, test runs, review agent outputs, Post-Development Checklist steps completed.
2. Evidence found: `USAGE=post-dev`. The plan is updated and moved to `archived/`.
3. No evidence (ideation only): `USAGE=post-ideation`. The plan is saved or refreshed in `active/` and stays there.

### 5. Scan Conversation Context

**Product context:** who benefits, the problem and pain points, success criteria, user flows and edge cases, what was explicitly deferred.

**Technical context (post-dev):**
- What was built, phase by phase: Done, Partial, or Dropped
- Decisions made during development: choice, alternatives, reason
- Deviations from the plan, and why
- ADR files created or edited (`/adr-create`, `/adr-update`), checked against "ADRs to Update or Create"
- Deliberate ADR overrides and the ADR edits that went with them
- Plan For Later items from `/review-team`
- Test results, and which Landing Criteria are met

### 6. Research

Spawn Explore sub-agents to:
- Verify every file path the plan mentions exists
- Check related plans in `docs/developer/*/active/` and `archived/`
- Confirm the ADR files named in the plan exist (`docs/adr/REGISTRY.md` rows: # | Folder | Title | Status) and see which changed on this branch. Nothing is committed before `/land`, so look at the working tree: `git diff --name-only origin/{base} -- docs/adr/` (committed and uncommitted tracked changes) plus untracked ADR files from `git status --porcelain -- docs/adr/`. `{base}` is your integration branch, for example `develop` or `staging` (with no integration branch, diff against the production branch; agents never open a PR into it)

### 7. Confirm and Ask About Gaps

Show a short summary of what will be written and ask the user to confirm or correct. Post-development with rich context gets a quick confirmation. Post-ideation or sparse context gets deeper probing, by category:

- **Product gaps:** who the user is, the problem, how success is measured, what is out of scope, the core flow
- **Technical gaps:** database or API changes, affected files, performance and security needs, rollback plan

Do not leave a required section empty. A required section that does not apply says so in one line.

### 8. Update the Plan

Edit the plan in place. Keep the template's sections, names, and order (`docs/templates/plan.md`). Do not delete or rename a section.

**Frontmatter:** `status` (`Planning` post-ideation, `Implemented` post-dev), `date` (keep the creation date), `branch`, `related-adrs` (add any ADR created during development).

**Post-dev updates:**
- **Implementation Phases:** mark each phase Done, Partial, or Dropped.
- **Deliberate ADR Overrides:** keep it. Never drop it. With no overrides it reads exactly: `None. Feature complies with all relevant ADRs and Chosen Tools.`
- **ADRs to Update or Create:** mark each row done (with the ADR file path) or record why it was not done.
- **Landing Criteria:** keep the list; tick the boxes that are met and note why any box is unmet.
- **Agent Quick Start:** update the files and areas so a maintainer can find the code that shipped.
- **As Built:** add this section (last in the template) with what was built, decisions made during development, deviations from the plan, ADR changes, Plan For Later items, and Landing Criteria results.

Only capture what was decided or done. Never invent decisions.

### 9. Move to archived/ (post-dev only)

Move the updated file from `docs/developer/{slug}/active/` to `docs/developer/{slug}/archived/` (a move, not a copy; use `git mv` when the file is tracked).

**Subfolder selection:**
- Glob `docs/developer/{slug}/archived/*/` to list existing subfolders (format `YYYYMM-{topic-kebab-case}/`)
- If one clearly matches the feature area, move the plan there
- If none matches, place it directly in `archived/`. Never create a new archive subfolder without proposing the name to the user and getting approval

Post-ideation: leave the plan in `active/`.

### 10. Verify Output

Show the final file path and summarize what was captured and any gaps still open. Then print the plan reference for the commit message (`/land` looks for this):

```
Feature plan reference (include in commit message):
Plan: docs/developer/{slug}/archived/[{subfolder}/]{filename}.md
```

## Key Behaviors

- **One plan, one file.** Update the plan of record; never write a second document for the same feature.
- **Overrides and Landing Criteria survive capture.** `/land` reads both from the archived plan.
- **Product first, technical second.** Lead with user value before architecture.
- **Don't invent decisions.** Capture only what was discussed or built.
- **Ask about gaps by category.** Distinguish product from technical missing info.
- **Scannable.** Bullets and tables over prose paragraphs.
- **Self-contained for agents.** Agent Quick Start lets a fresh agent find the code without a human.
- **Verify file paths.** Use sub-agents to confirm references exist.
- **Link to ADRs, suggest new ones.** If a decision made during development should outlive the plan and has no ADR row, say so and propose `/adr-create`.
- **Archived means historical.** Plans in `archived/` are point-in-time records; agents never treat them as current guidance. ADRs are the source of truth.
