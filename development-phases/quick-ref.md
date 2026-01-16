# Methodology Quick Reference

> Condensed version of `spec-driven-methodology.md`. Read this when planning work.

## When to Use Full Phase Planning

Use phases for:
- Multi-step features requiring design decisions
- Work spanning multiple sessions
- Changes touching multiple services/components
- Anything where "the right approach" isn't obvious

Skip phases for:
- Single-file fixes
- Simple additions with clear requirements
- Bug fixes with obvious solutions

## The Phase Sequence

```
phase_plan.md → INVESTIGATION → phase-context.md → requirements.md → design.md → tasks.md
      ↑                                                                              |
      └──────────────────── SYNC WHEN THINGS CHANGE ─────────────────────────────────┘
```

## Critical Protocols (Don't Skip These)

### Pre-Stage Investigation Gate

Before EACH stage (requirements, design, implementation):
1. Query `codebase-cartographer` for existing patterns and dependencies
2. Check historical phase docs in `development-phases/`
3. Verify database schema via `db-explorer` if DB-related

**Proceed only after receiving the briefing.**

### Decision Deferral

When you hit these, STOP and ask the human:
- Architecture choices
- UX decisions
- Scope changes
- Technology choices
- Anything marked `PENDING` in Decision Points

Present options with tradeoffs. Wait for input.

### Document Coherence

After editing ANY phase doc, ask: **"What else does this change?"**

Update affected docs. Log in Decision Log.

## Phase 0: Planning (The Orchestrator's Blueprint)

**Create `phase_plan.md` FIRST.** It contains:
- Objectives and success criteria
- Scope boundaries (in/out)
- Delegation plan (who does what)
- Quality gates (checkpoints before proceeding)

**You own this document.** Update it when:
- Decisions are made → add to Decision Log
- Work completes → update Progress Checkpoints
- Assumptions break → trigger document sync
- Sessions end → write Handoff Summary

## Investigation Phase

**Do not guess. Investigate.**

Before writing any phase document, validate assumptions:

| Bad | Good |
|-----|------|
| "Investigate the codebase" | "Can service X do Y? Check `path/to/code`" |
| "Research options" | "Compare A vs B: cost, complexity, fit with existing patterns" |
| "I assume this works" | "Verified at `file.ts:42` — function handles case X" |

Output: `INVESTIGATION-FINDINGS.md` with evidence, not opinions.

## Phase 1: Requirements

**What** needs to be built (not how).

- User stories: "As a [user], I want [goal], so that [benefit]"
- Acceptance criteria in EARS format:
  ```
  WHEN [trigger]
  IF [precondition]
  THE SYSTEM SHALL [behavior]
  ```

## Phase 2: Design

**How** it will be built.

- Architecture diagrams
- Interface/type definitions
- API contracts
- Data models
- Integration points

## Phase 3: Tasks

**Actionable implementation checklist.**

- Break into milestones
- Map dependencies
- Include test tasks
- Define "done" for each task

## Core Values (Enforce at Every Gate)

| Value | Check |
|-------|-------|
| **Synergy** | Are we reusing existing patterns? |
| **No Duplication** | Did we search before building? |
| **Precision** | Does scope match spec exactly? |
| **No Overengineering** | Is this the simplest solution? |
| **No Bloat** | Does every line serve a purpose? |

## Document Sync Triggers

Synchronize all phase docs when:
- Stakeholder feedback changes scope
- Review invalidates assumptions
- Implementation reveals design flaws
- Architecture decisions change

## Milestone Research Protocol

Before each milestone:
1. What exists NOW in codebase? (including prior milestone output)
2. What can we REUSE?
3. What patterns must we FOLLOW?
4. Are we about to DUPLICATE anything?

## Quality Gates

Don't proceed past a gate without explicit approval:

- **Gate 0**: Investigation complete, assumptions validated
- **Gate 1**: Context approved by stakeholder
- **Gate 2**: Requirements approved, EARS criteria complete
- **Gate 3**: Design approved, architecture reviewed
- **Gate 4**: Tasks approved, ready for implementation

## Recovery

Lost context? Start here:
1. Read `phase_plan.md`
2. Check Progress Checkpoints for current state
3. Read last Handoff Summary
4. Resume from last incomplete checkpoint

## Historical Phase Docs

Past phases are valuable context. They contain:
- **Verified decisions**: Why things are built a certain way
- **Working patterns**: Code that was reviewed and approved
- **Rationale**: Context that isn't in the code itself

Before modifying existing functionality:
1. Check `development-phases/` for relevant phases
2. Read the design.md and tasks.md for that area
3. Look for `phase_history` links in `.claude/codebase-map.yaml`

Don't re-litigate decisions already made. Build on them.

## Delegation Quick Reference

### Specialized Subagents

| Task | Subagent |
|------|----------|
| Understand what exists in a code area | `codebase-cartographer` |
| Verify database tables/columns | `db-explorer` |

### General Agents

| Task | Delegate To |
|------|-------------|
| Find files, explore structure | `subagent_type=Explore` |
| Deep code analysis | `subagent_type=general-purpose` with specific questions |
| Plan implementation approach | `subagent_type=Plan` |
| Run commands, builds, tests | `subagent_type=Bash` |

---

*For full details, see `spec-driven-methodology.md`*
