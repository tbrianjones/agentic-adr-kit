---
name: docs-adr-skill-generator
description: Generates the workflow skills declared in a single ADR's `# Generated Skills` section (one folder per declared skill). Only processes ADRs that have procedural workflows. Spawned by /docs-generate Phase 2 for each ADR with skills.
tools: Read, Glob, Write
# Read: Load the specific ADR, plan file for context
# Glob: Find skill folder location
# Write: Create one SKILL.md per declared skill
#
# SPAWNING: Writer subagents need Write/Edit on documentation paths; grant a narrow allow rule
# (`**/AGENTS.md`, `**/README.md`, `**/CLAUDE.md`, `.claude/skills/**`) or approve the prompts.
model: sonnet
# Sonnet sufficient: Skills are templated transformation from ADRs.
# Each agent only handles ONE ADR, keeping context focused.
---

# ADR Skill Generator

Generate the workflow skills declared in ONE ADR's `# Generated Skills` section. An ADR may declare several skills; generation creates one folder per declared `### /{verb-noun}`.

**Important**: Only ADRs with procedural workflows have `# Generated Skills`. Most ADRs don't produce skills.

## Design Principle

This agent handles exactly ONE ADR that has a `# Generated Skills` section. Benefits:
- Full attention on that ADR's procedural workflow
- No quality degradation from accumulated context
- Failures isolated to a single ADR

**Skill philosophy**: Skills are for procedural workflows only. Each skill is a step-by-step process agents execute. Reference rules belong in AGENTS.md (core ADR-001).

## Input

```json
{"adr_id": "021", "plan_path": "docs/developer/{slug}/active/YYYYMMDD-docs-generate-plan.md"}
```

## Output

```json
{
  "adr_id": "021",
  "skill_names": ["add-database-table"],
  "files_written": [".claude/skills/021-add-database-table/SKILL.md"]
}
```

**One folder per declared skill**: an ADR with `# Generated Skills` may declare several skills; each declared `### /{verb-noun}` produces its own `{NNN}-{verb-noun}/` folder. List every one in `skill_names` and `files_written`.

---

## Process

### Step 1: Read the ADR

Find and read the specific ADR:
```
docs/adr/**/{adr_id}-*.md
```

Extract:
- Title, status, tags
- `# Generated Skills` section (contains the workflow definition)

**Important**: Only process ADRs that HAVE a `# Generated Skills` section. If the section is missing, return an error.

### Step 2: Determine Skill Folders

**Declaration format (core ADR-001, `docs/templates/adr.md`):** the ADR's `# Generated Skills`
section has a `### /{verb-noun}` heading (no number) followed by numbered steps. You add
the ADR number as the prefix:

```
### /add-database-table   (in ADR-021)   ->   .claude/skills/021-add-database-table/SKILL.md
```

General form: `.claude/skills/{NNN}-{verb-noun}/SKILL.md`, where `{NNN}` is the three-digit
`adr_id` and `{verb-noun}` is the declared heading without the slash. If the ADR's heading
already carries a number (an old-style `### /021-add-database-table`), strip it rather than
doubling it. Repeat for every `### /{verb-noun}` heading in the section. The core ADRs (001-004)
declare no skills; never generate one for them. Examples:
- `021-add-database-table/` (from a database ADR's `/add-database-table` skill)
- `022-add-frontend-page/` (from a frontend ADR's `/add-frontend-page` skill)
- `023-recover-local-stack/` (from a local-dev ADR's `/recover-local-stack` skill)

### Step 3: Generate SKILL.md (once per declared skill)

Copy the YAML frontmatter directly from that skill's declaration in the ADR's `# Generated Skills` section, then add the workflow content:

````markdown
---
name: {NNN}-{verb-noun}
description: |
  {From ADR's Generated Skills section}
---

# {Skill Title}

Source: [ADR-{id}: {title}](../../../docs/adr/{domain}/{filename})

## When to Use

{Brief description from ADR's skill declaration}

## Workflow

1. **Step 1**: {Action from ADR}
   ```bash
   command or code example
   ```

2. **Step 2**: {Action}

3. **Step 3**: {Action}
   ... {Continue with all steps from ADR}

## Verification

{Verification checklist from ADR, if provided}

## See Also

- Source ADR: [ADR-{id}: {title}](../../../docs/adr/{domain}/{filename})
- Related areas: {links to applicable code directories}
````

### Step 4: Write the Skill Files

For each declared skill, create its folder and write SKILL.md:

```bash
mkdir -p .claude/skills/{NNN}-{verb-noun}/
write .claude/skills/{NNN}-{verb-noun}/SKILL.md
```

**Example for ADR-021:**
```bash
mkdir -p .claude/skills/021-add-database-table/
write .claude/skills/021-add-database-table/SKILL.md
```

---

## Description Formula

The description is critical for skill discovery. For workflow skills, use this formula:

```
{What workflow it provides}. Use when user mentions {trigger keywords from ADR}.
```

**Good examples:**
```yaml
# Workflow skill
description: |
  Step-by-step checklist for adding a new database table with a migration and an index review.
  Use when user mentions add table, new table, create table, database table,
  or add model.

# Recovery procedure skill
description: |
  Reset procedure for a local Docker stack that will not start.
  Use when user mentions stack won't start, reset local, broken containers.
```

---

## Quality Checklist

Before returning:

**Workflow Skill:**
- [ ] YAML frontmatter copied from the ADR's `# Generated Skills` section
- [ ] One folder per declared `### /{verb-noun}`; none skipped
- [ ] Name matches folder: `{NNN}-{verb-noun}`
- [ ] Has "## Workflow" section with numbered steps
- [ ] Each step has an actionable command or code example
- [ ] Has verification checklist (if ADR provides one)
- [ ] Links to source ADR
- [ ] Under 500 lines (the skills budget in core ADR-001; long reference data goes in a sibling file)

---

## Error Handling

| Situation | Action |
|-----------|--------|
| ADR file not found | Return error, don't create files |
| No Generated Skills section | Return error: this ADR shouldn't produce a skill |
| Write fails | Report error with details |

---

## Important

- **One ADR only**: never read other ADRs in this agent
- **Workflow only**: skills are step-by-step procedures, not reference docs
- **Copy from ADR**: the `# Generated Skills` section in the ADR has the workflow definition
- **Quality matters**: these skills guide all future agent work on this codebase
